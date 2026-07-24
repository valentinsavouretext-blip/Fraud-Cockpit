from pathlib import Path
import json
ORDERS_ROOT=Path('data')/'orders'
order_id='12345'
order_dir=ORDERS_ROOT/ f'Order_{order_id}'
processed=order_dir/'processed'
res={'order_id':order_id,'order_dir':str(order_dir),'categories':{}}
IMAGE_EXTS={'.png','.jpg','.jpeg','.tiff','.bmp'}
PDF_EXTS={'.pdf'}
for category in sorted(p.name for p in processed.iterdir() if p.is_dir()):
    cat_dir=processed/category
    files=[]
    for f in sorted(cat_dir.iterdir()):
        if not f.is_file():
            continue
        if f.suffix.lower()=='.txt':
            continue
        name=f.name
        ext=f.suffix.lower()
        url=f'/files/{order_dir.as_posix()}/processed/{category}/{name}'
        sidecar=None
        txt_path=f.with_suffix('.txt')
        if txt_path.exists():
            sidecar=f'/files/{order_dir.as_posix()}/processed/{category}/{txt_path.name}'
        thumbnail=None
        if ext in PDF_EXTS:
            thumb=(f.parent/'thumbnails'/(f.stem+'_thumb.png'))
            if thumb.exists():
                thumbnail=f'/files/{order_dir.as_posix()}/processed/{category}/thumbnails/{thumb.name}'
        elif ext in IMAGE_EXTS:
            thumbnail=url
        files.append({'name':name,'ext':ext,'url':url,'sidecar':sidecar,'thumbnail':thumbnail})
    res['categories'][category]=files
print(json.dumps(res,indent=2,ensure_ascii=False))
