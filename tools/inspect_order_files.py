from pathlib import Path
import json
root=Path('data')/ 'orders' / 'Order_12345' / 'processed'
out=[]
for cat in sorted([p for p in root.iterdir() if p.is_dir()]):
    items=[]
    for p in sorted(cat.iterdir()):
        items.append({'name':p.name,'is_file':p.is_file(),'is_dir':p.is_dir(),'path':str(p)})
    out.append({'category':cat.name,'items':items,'count':len(items)})
print(json.dumps(out,indent=2))
