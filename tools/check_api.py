import urllib.request, json
url='http://127.0.0.1:5000/api/order/12345'
try:
    with urllib.request.urlopen(url, timeout=5) as r:
        data=json.loads(r.read().decode('utf-8'))
        print(json.dumps(data, indent=2, ensure_ascii=False))
except Exception as e:
    print('Error:', e)
