from pathlib import Path
root=Path('data')/'orders'/'Order_12345'/'processed'
phr1=b'cla int'
phr2=b"date d'impression"
phr2b=b'date d impression'
found=[]
for pdf in root.rglob('*.pdf'):
    b=pdf.read_bytes()
    low=b.lower()
    if phr1 in low and (phr2 in low or phr2b in low):
        found.append(str(pdf))
print('PDF matches:', len(found))
for p in found:
    print(p)
