from tools.order_server import build_order_index
import json
idx = build_order_index('12345')
if idx is None:
    print('INDEX_NONE')
else:
    print('INDEX_OK')
    print('Categories:', ', '.join(sorted(idx.get('categories',{}).keys())))
    print(json.dumps({k: len(v) for k,v in idx['categories'].items()}, indent=2))
