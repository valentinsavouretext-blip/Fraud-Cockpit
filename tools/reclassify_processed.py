from pathlib import Path
import sys
# ensure project root is on sys.path so we can import src
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.document_classifier import DocumentProcessor

order_id='Order_12345'
order_dir=Path('data')/'orders'/order_id
processed_dir=order_dir/'processed'

dp=DocumentProcessor(base_order_dir=str(order_dir))

# collect files to reclassify (exclude thumbnails dir and .txt sidecars)
files_to_reclass=[]
for cat in processed_dir.iterdir():
    if not cat.is_dir():
        continue
    if cat.name=='Label':
        continue
    for p in sorted(cat.iterdir()):
        if p.is_dir():
            continue
        if p.suffix.lower()=='.txt':
            continue
        files_to_reclass.append(p)

print(f'Found {len(files_to_reclass)} files to reclassify')
for p in files_to_reclass:
    print('Reclassifying',p)
    try:
        dp.classify_document(str(p))
    except Exception as e:
        print('Error reclassifying',p, e)
print('Done')
