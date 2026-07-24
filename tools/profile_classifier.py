"""Profile the document classifier to identify performance bottlenecks."""

import sys
import time
import os
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.document_classifier import DocumentProcessor
import logging

# Set up detailed logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def profile_single_file(filepath):
    """Profile OCR processing for a single file with detailed timing."""
    print(f"\n{'='*80}")
    print(f"Processing: {os.path.basename(filepath)}")
    print(f"Size: {os.path.getsize(filepath) / 1024:.1f} KB")
    print(f"{'='*80}")
    
    # Create a temporary test directory
    test_dir = Path('data/orders/Profile_Test')
    test_dir.mkdir(parents=True, exist_ok=True)
    
    attachments_dir = test_dir / 'attachments'
    attachments_dir.mkdir(exist_ok=True)
    
    # Copy file to test directory
    import shutil
    test_file = attachments_dir / os.path.basename(filepath)
    shutil.copy(filepath, test_file)
    
    # Create processor
    dp = DocumentProcessor(base_order_dir=str(test_dir))
    
    # Profile the classification
    start_total = time.time()
    
    # Measure text extraction
    print(f"\n[1/3] Extracting text...")
    start_extract = time.time()
    
    if filepath.lower().endswith('.pdf'):
        text = dp.extract_text_from_pdf(str(test_file))
    else:
        text = dp.process_image(str(test_file))
    
    extract_time = time.time() - start_extract
    print(f"✓ Text extraction: {extract_time:.2f}s")
    
    if text:
        print(f"  - Extracted {len(text)} characters")
        print(f"  - Preview: {text[:100]}...")
    else:
        print("  - No text extracted")
    
    # Measure classification
    print(f"\n[2/3] Classifying...")
    start_classify = time.time()
    doc_type = dp.process_text(text)
    classify_time = time.time() - start_classify
    print(f"✓ Classification: {classify_time:.3f}s")
    print(f"  - Type: {doc_type or 'unclassified'}")
    
    # Measure file operations (move + sidecar)
    print(f"\n[3/3] File operations...")
    start_file = time.time()
    
    # Simulate the move operation timing
    dest_dir = test_dir / 'processed' / (doc_type or 'unclassified')
    dest_dir.mkdir(parents=True, exist_ok=True)
    
    file_time = time.time() - start_file
    print(f"✓ File operations: {file_time:.3f}s")
    
    total_time = time.time() - start_total
    
    print(f"\n{'='*80}")
    print(f"TOTAL TIME: {total_time:.2f}s")
    print(f"  - Text extraction: {extract_time:.2f}s ({extract_time/total_time*100:.1f}%)")
    print(f"  - Classification: {classify_time:.3f}s ({classify_time/total_time*100:.1f}%)")
    print(f"  - File operations: {file_time:.3f}s ({file_time/total_time*100:.1f}%)")
    print(f"{'='*80}\n")
    
    # Cleanup
    shutil.rmtree(test_dir)
    
    return {
        'file': os.path.basename(filepath),
        'size_kb': os.path.getsize(filepath) / 1024,
        'total': total_time,
        'extract': extract_time,
        'classify': classify_time,
        'file_ops': file_time,
        'doc_type': doc_type or 'unclassified'
    }

def main():
    """Profile all test files."""
    test_files_dir = Path('Test-run/attachments')
    
    if not test_files_dir.exists():
        print(f"Error: {test_files_dir} not found")
        return
    
    files = sorted(test_files_dir.glob('*'))
    files = [f for f in files if f.suffix.lower() in ['.pdf', '.jpg', '.jpeg', '.png', '.tiff', '.bmp']]
    
    print(f"\n{'#'*80}")
    print(f"# CLASSIFIER PERFORMANCE PROFILING")
    print(f"# Testing {len(files)} files")
    print(f"{'#'*80}\n")
    
    results = []
    total_start = time.time()
    
    # Test just a few files to start
    test_count = min(5, len(files))
    print(f"Testing first {test_count} files for quick analysis...\n")
    
    for i, filepath in enumerate(files[:test_count], 1):
        print(f"\n[{i}/{test_count}]")
        result = profile_single_file(str(filepath))
        results.append(result)
        time.sleep(0.5)  # Brief pause between files
    
    total_elapsed = time.time() - total_start
    
    # Summary
    print(f"\n{'#'*80}")
    print(f"# SUMMARY")
    print(f"{'#'*80}\n")
    
    avg_total = sum(r['total'] for r in results) / len(results)
    avg_extract = sum(r['extract'] for r in results) / len(results)
    
    print(f"Files processed: {len(results)}")
    print(f"Total elapsed: {total_elapsed:.2f}s")
    print(f"Average per file: {avg_total:.2f}s")
    print(f"Average extraction: {avg_extract:.2f}s")
    print(f"\nBreakdown by file type:")
    
    # Group by type
    pdfs = [r for r in results if r['file'].lower().endswith('.pdf')]
    images = [r for r in results if not r['file'].lower().endswith('.pdf')]
    
    if pdfs:
        avg_pdf = sum(r['total'] for r in pdfs) / len(pdfs)
        print(f"  PDFs ({len(pdfs)}): {avg_pdf:.2f}s average")
    
    if images:
        avg_img = sum(r['total'] for r in images) / len(images)
        print(f"  Images ({len(images)}): {avg_img:.2f}s average")
    
    print(f"\nBottlenecks:")
    print(f"  - Text extraction takes {avg_extract/avg_total*100:.1f}% of time")
    
    # Estimated time for all files
    if len(files) > test_count:
        estimated = avg_total * len(files)
        print(f"\nEstimated time for all {len(files)} files: {estimated:.1f}s ({estimated/60:.1f} minutes)")
        print(f"With parallel processing ({os.cpu_count()-1} workers): ~{estimated/(os.cpu_count()-1):.1f}s")

if __name__ == '__main__':
    main()
