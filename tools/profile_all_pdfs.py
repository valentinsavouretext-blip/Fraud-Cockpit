"""Profile all PDFs to see overall performance."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.document_classifier import DocumentProcessor

# Get all PDFs in Test-run/attachments
pdf_dir = Path("Test-run/attachments")
pdf_files = sorted(pdf_dir.glob("*.pdf"))

processor = DocumentProcessor()

print(f"Profiling {len(pdf_files)} PDFs...\n")
times = {}
total_time = 0

for pdf in pdf_files:
    start = time.time()
    text = processor.extract_text_from_pdf(pdf)
    doc_type = processor.process_text(text)
    elapsed = time.time() - start
    times[pdf.name] = elapsed
    total_time += elapsed
    print(f"{pdf.name:50s} {elapsed:6.2f}s -> {doc_type or 'unclassified'}")

print(f"\n{'='*70}")
print(f"Total: {total_time:.2f}s, Average per PDF: {total_time/len(pdf_files):.2f}s")
print(f"\nSlowest 3:")
for name, t in sorted(times.items(), key=lambda x: -x[1])[:3]:
    print(f"  {name:50s} {t:6.2f}s")
