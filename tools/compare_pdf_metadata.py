"""Compare PDF metadata to detect potential modifications."""
import pypdf
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Compare the two PR PDFs
pdf1 = Path('Test-run/attachments/PV iPhone 16 PM numérique .pdf')  # Fast, certified
pdf2 = Path('Test-run/attachments/Procès verbal vol iPhone 16 pro Max .pdf')  # Slow, 45s

for pdf in [pdf1, pdf2]:
    print(f'\n{pdf.name}:')
    reader = pypdf.PdfReader(str(pdf))
    meta = reader.metadata
    if meta:
        print(f'  Producer: {meta.get("/Producer", "N/A")}')
        print(f'  Creator: {meta.get("/Creator", "N/A")}')
        print(f'  ModDate: {meta.get("/ModDate", "N/A")}')
        print(f'  CreationDate: {meta.get("/CreationDate", "N/A")}')
    else:
        print('  No metadata')
    
    # Check for suspicious modifications
    if '/AcroForm' in reader.trailer.get('/Root', {}):
        print('  Has form fields')
    
    page = reader.pages[0]
    if '/Annots' in page:
        annots = page['/Annots']
        print(f'  Has annotations: {len(annots)}')
    
    # Check number of fonts
    if '/Resources' in page and '/Font' in page['/Resources']:
        fonts = page['/Resources']['/Font']
        print(f'  Fonts on page 1: {len(fonts)}')
