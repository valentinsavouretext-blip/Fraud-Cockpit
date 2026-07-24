from PIL import Image
import pytesseract
import os
import shutil
from datetime import datetime
import logging
import tempfile
import subprocess
import glob
import re
import time
from PIL import ImageOps
from pytesseract import Output
from concurrent.futures import ProcessPoolExecutor, as_completed
import multiprocessing

try:
    import pypdf
    PYPDF_AVAILABLE = True
except ImportError:
    PYPDF_AVAILABLE = False

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('document_classifier.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Performance optimization settings
OCR_CACHE_ENABLED = True  # Cache OCR results to avoid re-processing
SMART_ROTATION_ENABLED = True  # Only rotate if confidence is low
ROTATION_CONFIDENCE_THRESHOLD = 60  # Confidence threshold to skip rotation
MAX_IMAGE_DIMENSION = 2000  # Downscale images larger than this for faster OCR
MAX_PROCESSING_TIME = 20  # Maximum seconds per document (timeout protection)

# Document type definitions
DOCUMENT_TYPES = {
    'POD': {
        'english': ['proof of delivery'],
        'french': ['preuve de livraison']
    }
}

# POH classification keywords
DOCUMENT_TYPES['POH'] = {
    'english': ["drop-off receipt"],
    'french': ["preuve de dépôt"]
}


# Add PR classification keywords (note: actual matching uses regex patterns in process_text)
DOCUMENT_TYPES['PR'] = {
    'french': ["procès-verbal", "proces-verbal", "depot de plainte", "dépôt de plainte", "recepisse de declaration", "récépissé de déclaration", "compte rendu"]
}

# Ensure 'Label' exists as a known output directory (classification handled specially below)
DOCUMENT_TYPES['Label'] = {}

class DocumentProcessor:
    def __init__(self, base_order_dir: str | None = None):
        """If base_order_dir is provided, classifier will operate on that order's folders.
        Otherwise it falls back to the global data folders (backwards compatible).
        """
        # Default data dirs (backwards compatible)
        self.default_input_dir = os.path.join('data', 'test_files')
        self.default_output_dir = os.path.join('data', 'downloaded_files')
        self.default_processed_dir = os.path.join('data', 'processed_files')
        
        # OCR cache for performance
        self.ocr_cache = {}

        # If an order folder is given, use structured dirs under data/orders/Order_<id>
        if base_order_dir:
            self.order_base = base_order_dir
            self.input_dir = os.path.join(self.order_base, 'attachments')
            self.processed_dir = os.path.join(self.order_base, 'processed')
            self.output_dir = os.path.join(self.order_base, 'downloads')
        else:
            self.order_base = None
            self.input_dir = self.default_input_dir
            self.processed_dir = self.default_processed_dir
            self.output_dir = self.default_output_dir

        # Create necessary directories
        for directory in [self.input_dir, self.output_dir, self.processed_dir]:
            os.makedirs(directory, exist_ok=True)

        # Create subdirectories for classified documents
        for doc_type in DOCUMENT_TYPES.keys():
            os.makedirs(os.path.join(self.processed_dir, doc_type), exist_ok=True)

        # Create unclassified directory
        os.makedirs(os.path.join(self.processed_dir, 'unclassified'), exist_ok=True)
    
    def _get_file_hash(self, filepath):
        """Get a simple hash based on file size and modification time for caching."""
        try:
            stat = os.stat(filepath)
            return f"{stat.st_size}_{stat.st_mtime}"
        except Exception:
            return None
    
    def _get_cached_ocr(self, filepath):
        """Try to load cached OCR result from sidecar file."""
        if not OCR_CACHE_ENABLED:
            return None
        
        # Check for existing .txt sidecar in the same directory
        txt_path = os.path.splitext(filepath)[0] + '.txt'
        if os.path.exists(txt_path):
            try:
                file_hash = self._get_file_hash(filepath)
                txt_hash = self._get_file_hash(txt_path)
                
                # If txt file is newer than source, use it
                if file_hash and txt_hash:
                    with open(txt_path, 'r', encoding='utf-8') as f:
                        cached_text = f.read()
                    logger.info(f"Using cached OCR for {os.path.basename(filepath)}")
                    return cached_text
            except Exception as e:
                logger.debug(f"Could not load cached OCR: {e}")
        return None
    
    def _resize_for_ocr(self, img: Image.Image):
        """Resize image if too large to speed up OCR processing."""
        width, height = img.size
        max_dim = max(width, height)
        
        if max_dim > MAX_IMAGE_DIMENSION:
            scale = MAX_IMAGE_DIMENSION / max_dim
            new_width = int(width * scale)
            new_height = int(height * scale)
            logger.debug(f"Resizing image from {width}x{height} to {new_width}x{new_height}")
            return img.resize((new_width, new_height), Image.Resampling.LANCZOS)
        return img

    def process_text(self, text, is_certified_pdf=False):
        """Process extracted text and determine document type.
        
        Args:
            text: Extracted text from document
            is_certified_pdf: Boolean indicating if PDF has digital signature/certification
        """
        if not text:
            # If no text but PDF is certified with government indicators, likely PR
            if is_certified_pdf:
                logger.info("No text extracted but PDF is certified - classifying as PR")
                return 'PR'
            return None

        text_lower = text.lower()

        # Priority 1: Check POD first (most specific)
        if "proof of delivery" in text_lower or "preuve de livraison" in text_lower:
            return 'POD'

        # Priority 2: Check POH (before Label, since "preuve de dépôt" is POH/Label for Colissimo)
        # OCR can be noisy on Colissimo POH scans and miss accents or letters in "étiquette".
        colissimo_receipt_hint = (
            "colissimo" in text_lower and
            re.search(r"comment\s+utiliser\s+votre\s+[eé]ti\w+", text_lower)
        )
        if "drop-off receipt" in text_lower or \
           re.search(r"pr[eo]uve\s+de\s+d[eé]p[oô]t", text_lower) or \
           colissimo_receipt_hint:
            return 'POH'

        # Priority 3: Check PR (procès-verbal, depot de plainte, recepisse de declaration)
        # Use regex to handle variations in accents, hyphens, and spacing
        pr_patterns = [
            r"proc[eè]s[\s-]*verbal",  # procès-verbal, proces-verbal, PROCES-VERBAL, etc.
            r"d[eé]p[oô]t\s+de\s+plainte",  # depot de plainte, dépôt de plainte, etc.
            r"r[eé]c[eé]piss[eé]\s+de\s+d[eé]claration",  # recepisse de declaration with accent variations
            r"compte\s+rendu"  # compte rendu
        ]
        for pattern in pr_patterns:
            if re.search(pattern, text_lower):
                return 'PR'
        
        # Additional PR indicator: if PDF is certified, boost PR classification
        if is_certified_pdf:
            # Check for weaker PR indicators that might be present
            weak_pr_keywords = ['plainte', 'infraction', 'police', 'gendarmerie', 'tribunal']
            for keyword in weak_pr_keywords:
                if keyword in text_lower:
                    logger.info(f"Certified PDF with weak PR indicator '{keyword}' - classifying as PR")
                    return 'PR'

        # Priority 4: Check Label patterns
        has_date_print = bool(re.search(r"date\s+d\s*'?\s*impression", text, flags=re.IGNORECASE))

        # Chronopost Label: "MAR" + "CLA INT" + "date d'impression"
        if has_date_print and "mar" in text_lower and "cla int" in text_lower:
            return 'Label'

        # UPS Label: "UPS standard"
        if "ups standard" in text_lower:
            return 'Label'

        # DHL Label: "(J)" in PDF (simple check for "(j)" in text)
        if "(j)" in text_lower:
            return 'Label'

        # Generic Label: Just "date d'impression" alone can indicate POH (Chronopost POH)
        # So we only classify as Label if it has additional context
        # This is handled by the specific patterns above

        return None
    
    def process_image(self, image_path):
        """Process a single image and extract text"""
        try:
            # Try cache first
            cached = self._get_cached_ocr(image_path)
            if cached is not None:
                return cached
            
            img = Image.open(image_path)
            # Downscale large images for faster OCR
            img = self._resize_for_ocr(img)
            return self._ocr_image_with_rotations(img)
        except Exception as e:
            logger.error(f"Error processing image {image_path}: {e}")
            return None

    def _resize_for_ocr(self, img: Image.Image):
        """Resize image if too large to speed up OCR processing."""
        width, height = img.size
        max_dim = max(width, height)
        
        if max_dim > MAX_IMAGE_DIMENSION:
            scale = MAX_IMAGE_DIMENSION / max_dim
            new_width = int(width * scale)
            new_height = int(height * scale)
            logger.debug(f"Resizing image from {width}x{height} to {new_width}x{new_height}")
            return img.resize((new_width, new_height), Image.Resampling.LANCZOS)
        return img

    def _ocr_image_with_rotations(self, img: Image.Image):
        """Run OCR on an image trying multiple rotations and return the best text.

        Strategy: try rotations 0, 90, 270 degrees. For each rotation compute
        the sum of confidences returned by pytesseract (only positive confs).
        Pick the rotation with the highest total confidence. This handles
        horizontally and vertically oriented text.
        
        OPTIMIZATION: If smart rotation is enabled and initial confidence is high,
        skip trying other rotations.
        """
        try:
            candidates = []
            angles_to_try = [0, 90, 270]
            
            for i, angle in enumerate(angles_to_try):
                if angle == 0:
                    im = img.copy()
                else:
                    im = img.copy().rotate(angle, expand=True)

                # optional auto-orient using EXIF
                try:
                    im = ImageOps.exif_transpose(im)
                except Exception:
                    pass

                # run tesseract ONCE and get both confidence AND text from same call
                data = pytesseract.image_to_data(im, lang='fra+eng', output_type=Output.DICT)
                
                # parse confidences robustly (pytesseract may return strings, ints or floats)
                confs = []
                for c in data.get('conf', []):
                    try:
                        # convert to float first (handles 'nan', '-1', '95.000'), then to int
                        val = int(float(c))
                    except Exception:
                        continue
                    if val >= 0:
                        confs.append(val)
                
                total_conf = sum(confs) if confs else 0
                avg_conf = total_conf / len(confs) if confs else 0
                
                # Extract text from the data dict instead of calling image_to_string again
                words = []
                for j, word_text in enumerate(data.get('text', [])):
                    if word_text and word_text.strip():
                        # Only include words with positive confidence
                        try:
                            word_conf = int(float(data['conf'][j]))
                            if word_conf >= 0:
                                words.append(word_text)
                        except:
                            words.append(word_text)
                
                text = ' '.join(words)
                candidates.append((total_conf, avg_conf, text.strip()))
                
                # SMART ROTATION: If first rotation has high confidence, skip others
                if SMART_ROTATION_ENABLED and i == 0 and avg_conf >= ROTATION_CONFIDENCE_THRESHOLD:
                    logger.debug(f"High confidence ({avg_conf:.1f}), skipping rotation checks")
                    break

            # choose candidate with largest total confidence
            best = max(candidates, key=lambda t: t[0])
            return best[2] if best and best[2] else None
        except Exception as e:
            logger.error(f"OCR rotation error: {e}")
            try:
                return pytesseract.image_to_string(img, lang='fra+eng').strip()
            except Exception:
                return None

    def _check_pdf_certification(self, pdf_path):
        """Check if PDF has digital signature or government certification indicators.
        
        Returns True if the PDF appears to be officially certified/signed.
        This can be used as an additional indicator for PR documents.
        """
        if not PYPDF_AVAILABLE:
            return False
        
        try:
            reader = pypdf.PdfReader(str(pdf_path))
            
            # Check 1: Digital signature fields
            try:
                if '/AcroForm' in reader.trailer.get('/Root', {}):
                    acroform = reader.trailer['/Root']['/AcroForm']
                    if '/Fields' in acroform:
                        fields = acroform['/Fields']
                        for field in fields:
                            try:
                                field_obj = field.get_object()
                                if '/FT' in field_obj and field_obj['/FT'] == '/Sig':
                                    logger.info(f"PDF has digital signature field")
                                    return True
                            except:
                                pass
            except:
                pass
            
            # Check 2: Document permissions (signed PDFs often have these)
            try:
                catalog = reader.trailer.get('/Root', {})
                if '/Perms' in catalog:
                    perms = catalog['/Perms']
                    if '/DocMDP' in perms or '/UR3' in perms:
                        logger.info(f"PDF has document permissions (likely signed)")
                        return True
            except:
                pass
            
            # Check 3: Metadata indicators for government/official documents
            if reader.metadata:
                producer = str(reader.metadata.get('/Producer', '')).lower()
                creator = str(reader.metadata.get('/Creator', '')).lower()
                title = str(reader.metadata.get('/Title', '')).lower()
                subject = str(reader.metadata.get('/Subject', '')).lower()
                author = str(reader.metadata.get('/Author', '')).lower()
                
                # Government/official keywords
                official_keywords = [
                    'ministere', 'ministry', 'police', 'gendarmerie', 
                    'tribunal', 'prefecture', 'interieur', 'justice', 
                    'gouv.fr', 'government', 'procureur', 'parquet'
                ]
                
                metadata_text = f"{producer} {creator} {title} {subject} {author}"
                
                for keyword in official_keywords:
                    if keyword in metadata_text:
                        logger.info(f"PDF has government indicator in metadata: '{keyword}'")
                        return True
            
            return False
            
        except Exception as e:
            logger.debug(f"Error checking PDF certification: {e}")
            return False

    def _find_pdftoppm(self):
        """Search for pdftoppm executable inside project Extensions or on PATH."""
        # First try PATH
        exe = shutil.which('pdftoppm')
        if exe:
            return exe

        # Search inside Extensions directory (project root = parent of src)
        project_root = os.path.dirname(os.path.dirname(__file__))
        for root, dirs, files in os.walk(os.path.join(project_root, 'Extensions')):
            for name in files:
                if name.lower().startswith('pdftoppm'):
                    return os.path.join(root, name)
        return None

    def extract_text_from_pdf(self, pdf_path):
        """Convert first page of PDF to image using pdftoppm and run OCR.
        Returns text or None on failure.
        
        OPTIMIZATION: First try to extract text directly from PDF using pypdf
        (fast, no OCR needed). If that doesn't yield meaningful content or
        doesn't match known keywords, fall back to pdftoppm OCR.
        """
        # Try cache first
        cached = self._get_cached_ocr(pdf_path)
        if cached is not None:
            return cached
        
        # Fast path: Try direct text extraction from PDF first (no OCR)
        if PYPDF_AVAILABLE:
            try:
                import pypdf
                reader = pypdf.PdfReader(str(pdf_path))
                if len(reader.pages) > 0:
                    page = reader.pages[0]
                    text = page.extract_text()
                    if text and len(text.strip()) > 50:  # Meaningful content threshold
                        text_lower = text.lower()
                        # Check if it contains our document keywords (PR, POD, POH, Label indicators)
                        has_keywords = any(kw in text_lower for kw in [
                            'procès', 'proces', 'verbal', 'dépôt', 'depot', 'plainte',
                            'preuve de livraison', 'proof of delivery', 'epod',
                            'drop-off receipt', 'preuve de dépôt', 'chronopost', 'ups', 'dhl'
                        ])
                        if has_keywords:
                            logger.info(f"Extracted text directly from PDF using pypdf: {len(text)} chars (has keywords)")
                            return text.strip()
                        else:
                            logger.debug(f"pypdf extracted {len(text)} chars but no document keywords found, falling back to OCR")
            except Exception as e:
                logger.debug(f"Direct text extraction failed, falling back to OCR: {e}")
        
        # Fallback: Use pdftoppm + OCR
        pdftoppm = self._find_pdftoppm()
        if not pdftoppm:
            logger.error('pdftoppm not found (required to process PDFs). Place poppler pdftoppm in PATH or in Extensions/poppler.')
            return None

        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                out_prefix = os.path.join(tmpdir, 'page')
                # pdftoppm -png -f 1 -l 1 input.pdf out_prefix (only first page)
                cmd = [pdftoppm, '-png', '-f', '1', '-l', '1', str(pdf_path), out_prefix]
                # Suppress stderr to avoid console spam from font warning messages for problematic PDFs
                subprocess.check_call(cmd, stderr=subprocess.DEVNULL)

                # Process only the first page
                page_files = sorted(glob.glob(os.path.join(tmpdir, 'page*.png')))
                if page_files:
                    try:
                        img = Image.open(page_files[0])
                        # Downscale if needed
                        img = self._resize_for_ocr(img)
                        text = self._ocr_image_with_rotations(img)
                        return text.strip() if text else None
                    except Exception as e:
                        logger.error(f'Error OCRing first page image: {e}')
                        return None
                else:
                    logger.warning(f'No pages generated from PDF {pdf_path}')
                    return None
        except subprocess.CalledProcessError as e:
            logger.error(f'pdftoppm failed: {e}')
            return None
        except Exception as e:
            logger.error(f'Error extracting text from PDF {pdf_path}: {e}')
            return None
    
    def classify_document(self, filepath):
        """Classify a document and move it to the appropriate directory"""
        try:
            # Check if PDF has certification (additional PR indicator)
            is_certified_pdf = False
            if filepath.lower().endswith('.pdf') and PYPDF_AVAILABLE:
                is_certified_pdf = self._check_pdf_certification(filepath)
            
            # Process the document (handle images and PDFs)
            text = None
            lower = filepath.lower()
            if lower.endswith('.pdf'):
                text = self.extract_text_from_pdf(filepath)
            else:
                text = self.process_image(filepath)
            doc_type = self.process_text(text, is_certified_pdf=is_certified_pdf)
            
            # Determine destination directory
            if doc_type:
                dest_dir = os.path.join(self.processed_dir, doc_type)
            else:
                dest_dir = os.path.join(self.processed_dir, 'unclassified')
            
            # Move the file
            filename = os.path.basename(filepath)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            new_filename = f"{timestamp}_{filename}"
            dest_path = os.path.join(dest_dir, new_filename)
            
            shutil.move(filepath, dest_path)
            logger.info(f"Moved {filename} to {dest_path}")

            # Save OCR text sidecar for inspection
            try:
                if text:
                    txt_name = os.path.splitext(new_filename)[0] + '.txt'
                    txt_path = os.path.join(dest_dir, txt_name)
                    with open(txt_path, 'w', encoding='utf-8') as f:
                        f.write(text)
            except Exception as e:
                logger.error(f"Failed to write OCR sidecar for {filename}: {e}")
            
            return doc_type
            
        except Exception as e:
            logger.error(f"Error classifying document {filepath}: {e}")
            return None
    
    def process_directory(self, max_workers=None, progress_callback=None):
        """Process all files in the input directory using parallel processing.
        
        Args:
            max_workers: Maximum number of parallel workers. If None, uses CPU count.
            progress_callback: Optional callback function(current, total, filename, doc_type)
        """
        logger.info("Starting document processing")

        # If processing a specific order, wipe its processed folder to save space and avoid duplicates
        if self.order_base:
            try:
                if os.path.exists(self.processed_dir):
                    shutil.rmtree(self.processed_dir)
                    logger.info(f"Wiped processed directory: {self.processed_dir}")
                # Recreate the processed directory and subdirectories
                os.makedirs(self.processed_dir, exist_ok=True)
                for doc_type in DOCUMENT_TYPES.keys():
                    os.makedirs(os.path.join(self.processed_dir, doc_type), exist_ok=True)
                os.makedirs(os.path.join(self.processed_dir, 'unclassified'), exist_ok=True)
            except Exception as e:
                logger.error(f"Error wiping processed directory: {e}")

        # Collect all files to process
        files_to_process = []
        for filename in os.listdir(self.input_dir):
            if filename.lower().endswith(('.png', '.jpg', '.jpeg', '.tiff', '.bmp', '.pdf')):
                filepath = os.path.join(self.input_dir, filename)
                files_to_process.append(filepath)

        if not files_to_process:
            logger.info("No files to process")
            return

        # Determine number of workers
        if max_workers is None:
            max_workers = max(1, multiprocessing.cpu_count() - 1)  # Leave one CPU free
        
        logger.info(f"Processing {len(files_to_process)} files using {max_workers} workers")

        # Process files in parallel
        file_start_times = {}
        with ProcessPoolExecutor(max_workers=max_workers) as executor:
            # Submit all tasks and track start times
            future_to_file = {}
            for filepath in files_to_process:
                future = executor.submit(self.classify_document, filepath)
                future_to_file[future] = filepath
                file_start_times[filepath] = time.time()
            
            # Collect results as they complete with per-document timeout
            completed = 0
            remaining_futures = set(future_to_file.keys())
            
            while remaining_futures:
                # Use short timeout on as_completed to check periodically
                done_futures = []
                try:
                    for future in as_completed(remaining_futures, timeout=1.0):
                        done_futures.append(future)
                        break  # Process one at a time
                except TimeoutError:
                    # Check if any futures have exceeded MAX_PROCESSING_TIME
                    for future in list(remaining_futures):
                        filepath = future_to_file[future]
                        elapsed = time.time() - file_start_times[filepath]
                        if elapsed > MAX_PROCESSING_TIME:
                            filename = os.path.basename(filepath)
                            completed += 1
                            logger.warning(f"[{completed}/{len(files_to_process)}] {filename} exceeded max processing time ({elapsed:.2f}s), marking as timeout")
                            if progress_callback:
                                progress_callback(completed, len(files_to_process), filename, 'timeout', elapsed)
                            remaining_futures.remove(future)
                            done_futures.append(future)
                            break
                    continue
                
                # Process completed future
                if done_futures:
                    future = done_futures[0]
                    filepath = future_to_file[future]
                    filename = os.path.basename(filepath)
                    elapsed_time = time.time() - file_start_times[filepath]
                    completed += 1
                    remaining_futures.remove(future)
                    
                    # Skip if already marked as timeout
                    if elapsed_time > MAX_PROCESSING_TIME:
                        logger.info(f"[{completed}/{len(files_to_process)}] {filename} completed after timeout ({elapsed_time:.2f}s), skipping result")
                        continue
                    
                    try:
                        doc_type = future.result(timeout=0.1)
                        
                        if doc_type:
                            logger.info(f"[{completed}/{len(files_to_process)}] Classified {filename} as {doc_type} in {elapsed_time:.2f}s")
                        else:
                            logger.info(f"[{completed}/{len(files_to_process)}] Could not classify {filename} ({elapsed_time:.2f}s)")
                        
                        if progress_callback:
                            progress_callback(completed, len(files_to_process), filename, doc_type or 'unclassified', elapsed_time)
                        
                    except Exception as e:
                        logger.error(f"[{completed}/{len(files_to_process)}] Error processing {filename}: {e}")
                        if progress_callback:
                            progress_callback(completed, len(files_to_process), filename, 'error', elapsed_time)

        logger.info("Finished document processing")

def main():
    processor = DocumentProcessor()
    processor.process_directory()

if __name__ == "__main__":
    main()