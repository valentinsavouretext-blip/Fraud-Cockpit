from pathlib import Path
import re
root=Path('data')/'orders'/'Order_12345'/'processed'
phr1=re.compile(r'\bship\b', re.IGNORECASE)
phr2=re.compile(r"date\s+d\s*'?\s*impression", re.IGNORECASE)
found=[]
for txt in root.rglob('*.txt'):
    try:
        s=txt.read_text(encoding='utf-8')
    except Exception:
        try:
            s=txt.read_text(encoding='latin-1')
        except Exception:
            continue
    if phr1.search(s) and phr2.search(s):
        # determine original file name by removing _timestamp prefix if present
        stem=txt.stem
        # if stem contains timestamp prefix like YYYYMMDD_HHMMSS_name, try to strip
        parts=stem.split('_',2)
        if len(parts)>=3 and parts[0].isdigit() and parts[1].isdigit():
            original_name=parts[2]
        else:
            original_name=stem
        found.append({'txt':str(txt), 'original_candidate':original_name})

print('Matches found:', len(found))
for f in found:
    print(f['txt'], '->', f['original_candidate'])
