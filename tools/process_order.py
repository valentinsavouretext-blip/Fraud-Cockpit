"""
Simulate scraping/downloading attachments for an order, run OCR/classification on them,
and generate a DOCX report summarizing the classified files.

Usage:
    python tools/process_order.py --order 12345

This script currently simulates the download by copying files from `data/test_files/`.
It then uses `src.document_classifier.DocumentProcessor` to classify files in the order
and produces `order_summary.docx` inside the order folder.

Dependencies:
    pip install python-docx

"""
import argparse
import os
import shutil
import sys
from pathlib import Path

# Ensure project root is on sys.path so `src` package can be imported when running as a script
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.document_classifier import DocumentProcessor
from docx import Document
from docx.shared import Pt


def create_order_dirs(order_id: str) -> Path:
    base = Path('data') / 'orders' / f'Order_{order_id}'
    attachments = base / 'attachments'
    processed = base / 'processed'
    downloads = base / 'downloads'
    attachments.mkdir(parents=True, exist_ok=True)
    processed.mkdir(parents=True, exist_ok=True)
    downloads.mkdir(parents=True, exist_ok=True)
    return base


def simulate_download(order_base: Path):
    """Copy files from data/test_files into the order's attachments folder."""
    src_dir = Path('data') / 'test_files'
    dest = order_base / 'attachments'
    if not src_dir.exists():
        print(f"No test files found in {src_dir}. Place files there to simulate downloads.")
        return 0
    count = 0
    for item in src_dir.iterdir():
        if item.is_file():
            shutil.copy2(item, dest / item.name)
            count += 1
    return count


def build_docx_summary(order_base: Path):
    """Walk the processed folder for the order and build a DOCX summary listing files per classification and including OCR text."""
    processed = order_base / 'processed'
    doc = Document()
    doc.styles['Normal'].font.name = 'Calibri'
    doc.styles['Normal'].font.size = Pt(11)

    doc.add_heading(f'Order summary: {order_base.name}', level=1)

    # For each classification folder list files
    for folder in sorted(processed.iterdir()):
        if folder.is_dir():
            doc.add_heading(folder.name, level=2)
            files = list(folder.iterdir())
            if not files:
                doc.add_paragraph('No files')
                continue
            for f in files:
                p = doc.add_paragraph()
                p.add_run(f.name).bold = True
                # if OCR text file exists next to doc, include its content
                # our classifier currently moves original files; we can look for a .txt with same base name
                text_candidate = f.with_suffix('.txt')
                if text_candidate.exists():
                    doc.add_paragraph(text_candidate.read_text(encoding='utf-8'))
    out_path = order_base / 'order_summary.docx'
    doc.save(out_path)
    return out_path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--order', required=True, help='Order id to process (e.g. 12345)')
    args = parser.parse_args()

    order_id = args.order
    order_base = create_order_dirs(order_id)
    print(f'Created order folder: {order_base}')

    copied = simulate_download(order_base)
    print(f'Copied {copied} files into {order_base / "attachments"}')

    # Run classifier on this order
    processor = DocumentProcessor(base_order_dir=str(order_base))
    processor.process_directory()

    # Generate a DOCX summary
    try:
        summary = build_docx_summary(order_base)
        print(f'Order summary created: {summary}')
    except Exception as e:
        print(f'Could not create DOCX summary (python-docx may be missing): {e}')

    print('Done.')

if __name__ == '__main__':
    main()
