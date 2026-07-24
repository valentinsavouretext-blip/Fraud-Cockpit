import time
import statistics
import os
from pathlib import Path
from PIL import Image

# Add project root to import the processor
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.document_classifier import DocumentProcessor

ORDER_DIR = Path('data') / 'orders' / 'Order_12345'
PROCESSED = ORDER_DIR / 'processed'
PDF_EXTS = {'.pdf'}
IMAGE_EXTS = {'.png', '.jpg', '.jpeg', '.tiff', '.bmp'}

def gather_files():
    pdfs = []
    imgs = []
    if not PROCESSED.exists():
        return pdfs, imgs
    for cat in PROCESSED.iterdir():
        if not cat.is_dir():
            continue
        for f in sorted(cat.iterdir()):
            if not f.is_file():
                continue
            ext = f.suffix.lower()
            if ext in PDF_EXTS:
                pdfs.append(f)
            elif ext in IMAGE_EXTS:
                imgs.append(f)
    return pdfs, imgs


def time_pdf(dp, path):
    t0 = time.time()
    _ = dp.extract_text_from_pdf(str(path))
    return time.time() - t0


def time_image(dp, path):
    t0 = time.time()
    img = Image.open(path)
    _ = dp._ocr_image_with_rotations(img)
    return time.time() - t0


def human(seconds):
    if seconds < 60:
        return f"{seconds:.1f}s"
    m = seconds // 60
    s = seconds % 60
    return f"{int(m)}m{int(s)}s"


def main():
    pdfs, imgs = gather_files()
    print(f"Found {len(pdfs)} PDFs and {len(imgs)} images in {PROCESSED}")

    dp = DocumentProcessor(base_order_dir=str(ORDER_DIR))

    sample_pdfs = pdfs[:3]
    sample_imgs = imgs[:3]

    pdf_times = []
    img_times = []

    for p in sample_pdfs:
        print(f"Timing PDF: {p}")
        try:
            t = time_pdf(dp, p)
            print(f"  {human(t)}")
            pdf_times.append(t)
        except Exception as e:
            print(f"  Error: {e}")

    for i in sample_imgs:
        print(f"Timing Image: {i}")
        try:
            t = time_image(dp, i)
            print(f"  {human(t)}")
            img_times.append(t)
        except Exception as e:
            print(f"  Error: {e}")

    # Compute averages
    avg_pdf = statistics.mean(pdf_times) if pdf_times else None
    avg_img = statistics.mean(img_times) if img_times else None

    print('\nSummary:')
    if avg_pdf is not None:
        print(f"  Avg PDF OCR: {avg_pdf:.2f}s over {len(pdf_times)} samples")
    else:
        print("  No PDF samples")
    if avg_img is not None:
        print(f"  Avg Image OCR: {avg_img:.2f}s over {len(img_times)} samples")
    else:
        print("  No image samples")

    total_est = 0.0
    if avg_pdf is not None:
        total_est += avg_pdf * len(pdfs)
    if avg_img is not None:
        total_est += avg_img * len(imgs)

    print(f"\nEstimated total OCR time (sequential): {human(total_est)}")
    print("\nNotes: This is sequential estimate. Real runs may be slower/faster depending on CPU, Tesseract config, and using multiple processes.")

if __name__ == '__main__':
    main()
