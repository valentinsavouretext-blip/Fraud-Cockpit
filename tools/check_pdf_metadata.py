"""Check PDF metadata for PR document indicators."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

try:
    import pypdf
    
    test_files = [
        'data/orders/Order_12345/processed/PR/20251128_103720_PV iPhone 16 PM numérique .pdf',
        'Test-run/attachments/PV.pdf',
        'Test-run/attachments/Procès verbal vol iPhone 16 pro Max .pdf',
        'Test-run/attachments/1105649193-Signature ePOD-English.pdf',
        'Test-run/attachments/POD_2928308865.pdf'
    ]
    
    print("\n" + "="*80)
    print("PDF METADATA ANALYSIS FOR PR INDICATORS")
    print("="*80 + "\n")
    
    for filepath in test_files:
        path = Path(filepath)
        if not path.exists():
            continue
        
        print(f"\n{path.name}")
        print("-" * 80)
        
        try:
            reader = pypdf.PdfReader(str(path))
            
            # Get metadata
            if reader.metadata:
                for key, value in reader.metadata.items():
                    print(f"{key:20s}: {value}")
            
            # Check producer/creator for government indicators
            producer = str(reader.metadata.get('/Producer', '')).lower() if reader.metadata else ''
            creator = str(reader.metadata.get('/Creator', '')).lower() if reader.metadata else ''
            title = str(reader.metadata.get('/Title', '')).lower() if reader.metadata else ''
            subject = str(reader.metadata.get('/Subject', '')).lower() if reader.metadata else ''
            
            # Look for PR indicators in metadata
            pr_indicators = []
            
            government_keywords = ['ministere', 'ministry', 'police', 'gendarmerie', 'tribunal', 
                                  'prefecture', 'interieur', 'justice', 'gouv', 'government']
            
            for keyword in government_keywords:
                if keyword in producer or keyword in creator or keyword in title or keyword in subject:
                    pr_indicators.append(f"Found '{keyword}' in metadata")
            
            if pr_indicators:
                print(f"\n✓ PR INDICATORS:")
                for indicator in pr_indicators:
                    print(f"  - {indicator}")
            else:
                print(f"\n✗ No PR indicators in metadata")
                
        except Exception as e:
            print(f"Error: {e}")
    
except ImportError:
    print("pypdf not installed")
