"""Test reading PDF signatures/certificates."""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

def check_pdf_signature_pypdf():
    """Check if we can read PDF signatures using PyPDF2/pypdf."""
    try:
        import pypdf
        
        test_files = [
            'data/orders/Order_12345/processed/PR/20251128_103720_PV iPhone 16 PM numérique .pdf',
            'Test-run/attachments/PV.pdf',
            'Test-run/attachments/Procès verbal vol iPhone 16 pro Max .pdf',
            'Test-run/attachments/1105649193-Signature ePOD-English.pdf'
        ]
        
        print("\n" + "="*80)
        print("PDF SIGNATURE DETECTION TEST (pypdf)")
        print("="*80 + "\n")
        
        for filepath in test_files:
            path = Path(filepath)
            if not path.exists():
                print(f"✗ File not found: {path.name}")
                continue
            
            print(f"\nChecking: {path.name}")
            print("-" * 80)
            
            try:
                reader = pypdf.PdfReader(str(path))
                
                # Check for signature fields
                has_signature = False
                
                # Method 1: Check metadata
                if reader.metadata:
                    print(f"Metadata keys: {list(reader.metadata.keys())}")
                
                # Method 2: Check for AcroForm with signature fields
                if '/AcroForm' in reader.trailer.get('/Root', {}):
                    acroform = reader.trailer['/Root']['/AcroForm']
                    print(f"Has AcroForm: Yes")
                    if '/Fields' in acroform:
                        fields = acroform['/Fields']
                        print(f"Number of fields: {len(fields)}")
                        for field in fields:
                            field_obj = field.get_object()
                            if '/FT' in field_obj and field_obj['/FT'] == '/Sig':
                                has_signature = True
                                print(f"✓ Found signature field: {field_obj.get('/T', 'unnamed')}")
                
                # Method 3: Check catalog for signatures
                catalog = reader.trailer.get('/Root', {})
                if '/Perms' in catalog:
                    perms = catalog['/Perms']
                    if '/DocMDP' in perms or '/UR3' in perms:
                        has_signature = True
                        print(f"✓ Found document permissions (likely signed)")
                
                # Method 4: Check each page for signature annotations
                for page_num, page in enumerate(reader.pages):
                    if '/Annots' in page:
                        annots = page['/Annots']
                        for annot in annots:
                            annot_obj = annot.get_object()
                            if '/Subtype' in annot_obj and annot_obj['/Subtype'] == '/Widget':
                                if '/FT' in annot_obj and annot_obj['/FT'] == '/Sig':
                                    has_signature = True
                                    print(f"✓ Found signature widget on page {page_num + 1}")
                
                result = "✓ SIGNED" if has_signature else "✗ NOT SIGNED"
                print(f"\nResult: {result}")
                
            except Exception as e:
                print(f"Error reading PDF: {e}")
        
        return True
        
    except ImportError:
        print("pypdf not installed")
        return False

def check_pdf_signature_pymupdf():
    """Check if we can read PDF signatures using PyMuPDF (fitz)."""
    try:
        import fitz  # PyMuPDF
        
        test_files = [
            'data/orders/Order_12345/processed/PR/20251127_104032_PV iPhone 16 PM numérique .pdf',
            'data/orders/Order_12345/processed/unclassified/20251127_104033_PV.pdf',
            'data/orders/Order_12345/processed/POD/20251128_103712_1105649193-Signature ePOD-English.pdf'
        ]
        
        print("\n" + "="*80)
        print("PDF SIGNATURE DETECTION TEST (PyMuPDF)")
        print("="*80 + "\n")
        
        for filepath in test_files:
            path = Path(filepath)
            if not path.exists():
                print(f"✗ File not found: {path.name}")
                continue
            
            print(f"\nChecking: {path.name}")
            print("-" * 80)
            
            try:
                doc = fitz.open(str(path))
                
                # Check for signatures
                has_signature = False
                
                # Method 1: Check form fields
                for page in doc:
                    widgets = page.widgets()
                    if widgets:
                        for widget in widgets:
                            if widget.field_type == fitz.PDF_WIDGET_TYPE_SIGNATURE:
                                has_signature = True
                                print(f"✓ Found signature field: {widget.field_name}")
                
                # Method 2: Check metadata
                metadata = doc.metadata
                if metadata:
                    print(f"Metadata: {metadata}")
                
                result = "✓ SIGNED" if has_signature else "✗ NOT SIGNED"
                print(f"\nResult: {result}")
                
                doc.close()
                
            except Exception as e:
                print(f"Error reading PDF: {e}")
        
        return True
        
    except ImportError:
        print("PyMuPDF (fitz) not installed")
        return False

def main():
    """Test available PDF libraries."""
    
    # Try pypdf first (most common)
    if check_pdf_signature_pypdf():
        pass
    elif check_pdf_signature_pymupdf():
        pass
    else:
        print("\nNo suitable PDF library found.")
        print("Install one with: pip install pypdf")

if __name__ == '__main__':
    main()
