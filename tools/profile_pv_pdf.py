"""Profile PV.pdf processing to identify bottleneck."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.document_classifier import DocumentProcessor

# Profile PV.pdf
pdf_file = Path("Test-run/attachments/PV.pdf")
processor = DocumentProcessor()

print(f"Profiling {pdf_file}...\n")

# Profile PDF certification check
print("1. PDF Certification Check:")
start = time.time()
is_certified = processor._check_pdf_certification(pdf_file)
cert_time = time.time() - start
print(f"   Time: {cert_time:.2f}s")
print(f"   Result: {is_certified}\n")

# Profile PDF text extraction
print("2. PDF Text Extraction:")
start = time.time()
text = processor.extract_text_from_pdf(pdf_file)
extract_time = time.time() - start
print(f"   Time: {extract_time:.2f}s")
print(f"   Text length: {len(text) if text else 0} chars\n")

# Profile text processing/classification
print("3. Text Classification:")
start = time.time()
doc_type = processor.process_text(text, is_certified_pdf=is_certified)
class_time = time.time() - start
print(f"   Time: {class_time:.2f}s")
print(f"   Classification: {doc_type}\n")

total_time = cert_time + extract_time + class_time
print(f"TOTAL TIME: {total_time:.2f}s")
print(f"  - PDF Certification Check: {cert_time:.2f}s ({100*cert_time/total_time:.1f}%)")
print(f"  - Text Extraction: {extract_time:.2f}s ({100*extract_time/total_time:.1f}%)")
print(f"  - Classification: {class_time:.2f}s ({100*class_time/total_time:.1f}%)")
