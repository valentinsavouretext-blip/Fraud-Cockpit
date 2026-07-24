"""Local Flask server to view orders and interact with the classifier.

Endpoints:
- GET  /order_viewer.html               -> static HTML UI (served from src/)
- GET  /api/order/<order_id>           -> JSON listing processed files per category
- POST /api/order/<order_id>/classify  -> run classifier on order (returns status)
- GET  /api/order/<order_id>/progress  -> get classification progress (SSE)
- GET  /files/<path:relpath>           -> serve file under data/orders/

Run: python tools/order_server.py
Open: http://127.0.0.1:5000/order_viewer.html
"""
from flask import Flask, jsonify, send_from_directory, request, redirect, Response
import os
import sys
import subprocess
import logging
import time
import threading
from pathlib import Path
from datetime import datetime

try:
    import pypdf
    PYPDF_AVAILABLE = True
except ImportError:
    PYPDF_AVAILABLE = False

# add project root to sys.path so we can import DocumentProcessor
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.document_classifier import DocumentProcessor
from src.attachment_downloader import download_attachments_sync

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global progress tracking
progress_data = {}
progress_lock = threading.Lock()

# Serve static UI from the project's src folder but avoid mounting it at the root
# (mounting static files at '' can shadow API routes and cause HTML 404 pages to be
# returned for API requests). Use '/static' so API routes like /api/... are not
# intercepted by the static file handler.
app = Flask(__name__, static_folder='..\\src', static_url_path='/static')

def check_pdf_certification(pdf_path: Path) -> dict:
    """Check if PDF has digital signature or government certification indicators.
    
    Returns: dict with 'certified' bool and 'signature_info' dict containing:
             - signer: Name of signer if available
             - timestamp: Signature timestamp if available
             - reason: Reason for signature if available
             - authority: Government authority name if detected
             - potentially_modified: True if PDF shows signs of tampering/modification
    """
    result = {
        'certified': False,
        'signature_info': {
            'signer': None,
            'timestamp': None,
            'reason': None,
            'authority': None,
            'potentially_modified': False
        }
    }
    
    if not PYPDF_AVAILABLE:
        return result
    
    try:
        reader = pypdf.PdfReader(str(pdf_path))
        
        # Check for suspicious PDF creation methods (photos, scans, non-official tools)
        if reader.metadata:
            producer = str(reader.metadata.get('/Producer', '')).lower()
            creator = str(reader.metadata.get('/Creator', '')).lower()
            
            # Red flags: iOS photo conversion, mobile apps, image-to-PDF tools
            suspicious_producers = [
                'ios', 'iphone', 'quartz pdfcontext', 'android', 
                'camscanner', 'adobe scan', 'mobile', 'photo'
            ]
            
            if any(flag in producer for flag in suspicious_producers):
                result['signature_info']['potentially_modified'] = True
                logger.warning(f"PDF may be a photo/scan (Producer: {producer})")
        
        # Check for digital signature fields
        try:
            if '/AcroForm' in reader.trailer.get('/Root', {}):
                acroform = reader.trailer['/Root']['/AcroForm']
                if '/Fields' in acroform:
                    fields = acroform['/Fields']
                    for field in fields:
                        try:
                            field_obj = field.get_object()
                            if '/FT' in field_obj and field_obj['/FT'] == '/Sig':
                                result['certified'] = True
                                # Try to extract signer info
                                if '/V' in field_obj:
                                    sig_dict = field_obj['/V']
                                    if '/Name' in sig_dict:
                                        result['signature_info']['signer'] = str(sig_dict['/Name'])
                                    if '/Reason' in sig_dict:
                                        result['signature_info']['reason'] = str(sig_dict['/Reason'])
                                    if '/M' in sig_dict:
                                        result['signature_info']['timestamp'] = str(sig_dict['/M'])
                                return result
                        except:
                            pass
        except:
            pass
        
        # Check for document permissions
        try:
            catalog = reader.trailer.get('/Root', {})
            if '/Perms' in catalog:
                perms = catalog['/Perms']
                if '/DocMDP' in perms or '/UR3' in perms:
                    result['certified'] = True
        except:
            pass
        
        # Check metadata for government indicators
        if reader.metadata:
            producer = str(reader.metadata.get('/Producer', '')).lower()
            creator = str(reader.metadata.get('/Creator', '')).lower()
            title = str(reader.metadata.get('/Title', '')).lower()
            subject = str(reader.metadata.get('/Subject', '')).lower()
            author = str(reader.metadata.get('/Author', '')).lower()
            
            official_keywords = [
                'ministere', 'ministry', 'police', 'gendarmerie', 
                'tribunal', 'prefecture', 'interieur', 'justice', 
                'gouv.fr', 'government', 'procureur', 'parquet'
            ]
            
            metadata_text = f"{producer} {creator} {title} {subject} {author}"
            
            for keyword in official_keywords:
                if keyword in metadata_text:
                    result['certified'] = True
                    result['signature_info']['authority'] = author or producer or 'Government Authority'
                    break
        
        return result
        
    except Exception as e:
        logger.debug(f"Error checking PDF certification: {e}")
        return result

def generate_pdf_thumbnail(pdf_path: Path) -> Path:
    """Generate a thumbnail for a PDF file using pdftoppm."""
    thumb_dir = pdf_path.parent / 'thumbnails'
    thumb_dir.mkdir(exist_ok=True)
    thumb_path = thumb_dir / f'{pdf_path.stem}_thumb.png'
    
    if not thumb_path.exists():
        poppler_path = Path('Extensions/poppler-25.07.0/Library/bin/pdftoppm.exe')
        if poppler_path.exists():
            try:
                subprocess.run([
                    str(poppler_path),
                    '-png',
                    '-singlefile',
                    '-scale-to', '400',
                    str(pdf_path),
                    str(thumb_path.with_suffix(''))
                ], check=True)
            except subprocess.CalledProcessError as e:
                # Poppler failed for this PDF (font issues, malformed PDF, etc.).
                # Log and skip thumbnail generation rather than letting the
                # whole index builder crash and return an HTML 500 which the
                # frontend tries to parse as JSON.
                print(f"pdftoppm failed for {pdf_path}: {e}")
                return None
            except Exception as e:
                print(f"Unexpected error while generating thumbnail for {pdf_path}: {e}")
                return None
    
    return thumb_path if thumb_path.exists() else None

ORDERS_ROOT = Path('data') / 'orders'

IMAGE_EXTS = {'.png', '.jpg', '.jpeg', '.tiff', '.bmp'}
PDF_EXTS = {'.pdf'}


def _format_bytes(size: int) -> str:
    units = ['B', 'KB', 'MB', 'GB', 'TB']
    value = float(size)
    for unit in units:
        if value < 1024 or unit == units[-1]:
            return f"{value:.2f} {unit}" if unit != 'B' else f"{int(value)} {unit}"
        value /= 1024


def _safe_iso(ts: float) -> str:
    try:
        return datetime.fromtimestamp(ts).isoformat()
    except Exception:
        return None


def extract_file_metadata(file_path: Path) -> dict:
    """Return read-only metadata for a file without modifying file content."""
    metadata = {}
    try:
        st = file_path.stat()
        metadata.update({
            'path': file_path.as_posix(),
            'name': file_path.name,
            'extension': file_path.suffix.lower(),
            'size_bytes': st.st_size,
            'size_human': _format_bytes(st.st_size),
            'created_at': _safe_iso(st.st_ctime),
            'modified_at': _safe_iso(st.st_mtime)
        })
    except Exception as e:
        return {'error': f'Unable to read file stat: {e}'}

    ext = file_path.suffix.lower()

    if ext in PDF_EXTS and PYPDF_AVAILABLE:
        try:
            reader = pypdf.PdfReader(str(file_path))
            metadata['pdf_pages'] = len(reader.pages)
            metadata['pdf_encrypted'] = bool(getattr(reader, 'is_encrypted', False))
            if reader.metadata:
                raw = {}
                for k, v in reader.metadata.items():
                    key = str(k).lstrip('/')
                    raw[key] = str(v)
                metadata['pdf_metadata'] = raw
        except Exception as e:
            metadata['pdf_metadata_error'] = str(e)

    if ext in IMAGE_EXTS:
        try:
            from PIL import Image

            with Image.open(file_path) as img:
                metadata['image_format'] = img.format
                metadata['image_mode'] = img.mode
                metadata['image_width'] = img.width
                metadata['image_height'] = img.height

                exif_data = img.getexif()
                if exif_data:
                    selected_tags = {
                        271: 'make',
                        272: 'model',
                        305: 'software',
                        306: 'datetime',
                        274: 'orientation'
                    }
                    exif_clean = {}
                    for tag_id, friendly in selected_tags.items():
                        if tag_id in exif_data:
                            exif_clean[friendly] = str(exif_data.get(tag_id))
                    if exif_clean:
                        metadata['image_exif'] = exif_clean
        except Exception as e:
            metadata['image_metadata_error'] = str(e)

    return metadata


def build_order_index(order_id: str):
    order_dir = ORDERS_ROOT / f'Order_{order_id}'
    processed = order_dir / 'processed'
    if not processed.exists():
        return None

    # Load timing metadata if available
    import json
    timing_data = {}
    timing_file = order_dir / 'processing_times.json'
    if timing_file.exists():
        try:
            with open(timing_file, 'r') as f:
                timing_data = json.load(f)
        except Exception as e:
            logger.warning(f"Could not load timing metadata: {e}")

    index = {}
    for category in sorted(p.name for p in processed.iterdir() if p.is_dir()):
        cat_dir = processed / category
        files = []
        for f in sorted(cat_dir.iterdir()):
            # skip directories and treat sidecar .txt files as auxiliary (don't list them separately)
            if not f.is_file():
                continue
            if f.suffix.lower() == '.txt':
                # OCR/text sidecars exist alongside originals; we'll attach them but not list them
                continue
            name = f.name
            ext = f.suffix.lower()
            url = f'/files/{order_dir.as_posix()}/processed/{category}/{name}'
            sidecar = None
            txt_path = f.with_suffix('.txt')
            if txt_path.exists():
                sidecar = f'/files/{order_dir.as_posix()}/processed/{category}/{txt_path.name}'

            thumbnail = None
            if ext.lower() in PDF_EXTS:
                thumb = generate_pdf_thumbnail(f)
                if thumb:
                    thumbnail = f'/files/{order_dir.as_posix()}/processed/{category}/thumbnails/{thumb.name}'
            elif ext.lower() in IMAGE_EXTS:
                thumbnail = url  # For images, use the image itself as thumbnail

            # Check for PDF certification (for PR documents)
            file_data = {
                'name': name,
                'ext': ext,
                'url': url,
                'sidecar': sidecar,
                'thumbnail': thumbnail,
                'metadata': extract_file_metadata(f)
            }
            
            # Only check certification for PR category PDFs
            if category == 'PR' and ext.lower() in PDF_EXTS:
                cert_result = check_pdf_certification(f)
                file_data['certified'] = cert_result['certified']
                if cert_result['certified']:
                    file_data['signature_info'] = cert_result['signature_info']
            
            # Attach processing time if available (strip timestamp from name)
            original_name = '_'.join(name.split('_')[2:]) if '_' in name else name
            if original_name in timing_data:
                file_data['processing_time'] = timing_data[original_name]['time']

            files.append(file_data)
        index[category] = files
    return {'order_id': order_id, 'order_dir': order_dir.as_posix(), 'categories': index}


@app.route('/api/order/<order_id>', methods=['GET'])
def api_get_order(order_id):
    try:
        idx = build_order_index(order_id)
    except Exception as e:
        # Return JSON error so the frontend doesn't try to parse an HTML traceback
        return jsonify({'error': 'internal error', 'details': str(e)}), 500

    if idx is None:
        return jsonify({'error': 'order not found or not processed yet'}), 404
    return jsonify(idx)


@app.route('/api/order/<order_id>/classify', methods=['POST'])
def api_classify_order(order_id):
    order_dir = ORDERS_ROOT / f'Order_{order_id}'
    if not order_dir.exists():
        order_dir.mkdir(parents=True, exist_ok=True)
    
    attachments_dir = order_dir / 'attachments'
    
    def run_classification():
        try:
            # Initialize progress
            with progress_lock:
                progress_data[order_id] = {
                    'status': 'downloading',
                    'current': 0,
                    'total': 0,
                    'filename': '',
                    'doc_type': '',
                    'start_time': time.time(),
                    'completed': False,
                    'error': None
                }
            
            # Step 1: Download attachments using Playwright
            logger.info(f"Downloading attachments for order {order_id}")
            downloaded_count = download_attachments_sync(order_id, attachments_dir)
            logger.info(f"Downloaded {downloaded_count} attachments")
            
            # Step 2: Run classifier on downloaded files
            logger.info(f"Running classifier for order {order_id}")
            
            with progress_lock:
                progress_data[order_id]['status'] = 'classifying'
                progress_data[order_id]['total'] = downloaded_count
                progress_data[order_id]['file_times'] = {}  # Track processing time per file
            
            def progress_callback(current, total, filename, doc_type, elapsed_time=None):
                with progress_lock:
                    progress_data[order_id].update({
                        'current': current,
                        'total': total,
                        'filename': filename,
                        'doc_type': doc_type
                    })
                    # Store individual file processing times
                    if elapsed_time is not None:
                        progress_data[order_id]['file_times'][filename] = {
                            'time': elapsed_time,
                            'category': doc_type
                        }
            
            dp = DocumentProcessor(base_order_dir=str(order_dir))
            dp.process_directory(progress_callback=progress_callback)
            
            end_time = time.time()
            elapsed = end_time - progress_data[order_id]['start_time']
            
            # Save timing metadata to file
            import json
            timing_file = order_dir / 'processing_times.json'
            try:
                with open(timing_file, 'w') as f:
                    json.dump(progress_data[order_id]['file_times'], f, indent=2)
            except Exception as e:
                logger.error(f"Failed to save timing metadata: {e}")
            
            with progress_lock:
                progress_data[order_id].update({
                    'status': 'completed',
                    'completed': True,
                    'elapsed_time': elapsed
                })
            
            logger.info(f"Classification complete for order {order_id} in {elapsed:.2f}s")
            
        except Exception as e:
            logger.error(f"Classification failed for order {order_id}: {e}")
            with progress_lock:
                progress_data[order_id].update({
                    'status': 'error',
                    'completed': True,
                    'error': str(e)
                })
    
    # Run classification in background thread
    thread = threading.Thread(target=run_classification)
    thread.daemon = True
    thread.start()
    
    return jsonify({'status': 'started', 'order_id': order_id})


@app.route('/api/order/<order_id>/progress', methods=['GET'])
def api_get_progress(order_id):
    """Get current progress for order classification (for polling)"""
    with progress_lock:
        if order_id not in progress_data:
            return jsonify({'status': 'not_started'})
        return jsonify(progress_data[order_id])


@app.route('/files/<path:relpath>')
def serve_file(relpath):
    # relpath will be like data/orders/Order_12345/processed/POD/filename
    full = Path(relpath)
    # ensure the path doesn't try to escape
    safe_root = Path.cwd()
    file_path = safe_root / full
    if not file_path.exists():
        return ('Not found', 404)
    return send_from_directory(str(file_path.parent), path=file_path.name)


@app.route('/order_viewer.html')
def order_viewer():
    return app.send_static_file('order_viewer.html')


@app.route('/')
def index():
    return redirect('/order_viewer.html')


if __name__ == '__main__':
    print('Starting order server at http://127.0.0.1:5000')
    app.run(debug=True)
