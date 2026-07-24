from pathlib import Path
root=Path('data')/'orders'/'Order_12345'/'processed'
for term in ['cla','cla int','date d','date']:
    print('\nSearching for term:',term)
    for txt in root.rglob('*.txt'):
        try:
            s=txt.read_text(encoding='utf-8').lower()
        except Exception:
            try:
                s=txt.read_text(encoding='latin-1').lower()
            except Exception:
                continue
        if term in s:
            print(' ',term,'in',txt)
