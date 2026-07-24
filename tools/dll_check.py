import ctypes, traceback
paths=[
 r"C:\Program Files\Git\mingw64\bin\libiconv-2.dll",
 r"C:\Program Files\Tesseract-OCR\libiconv-2.dll",
 r"C:\Users\firstname.lastname\AppData\Local\Programs\Python\Python314\Lib\site-packages\pyzbar\libiconv.dll",
 r"C:\Users\firstname.lastname\AppData\Local\Programs\Python\Python314\Lib\site-packages\pyzbar\libzbar-64.dll"
]
for p in paths:
    print('---')
    print('Trying',p)
    try:
        ctypes.WinDLL(p)
        print('Loaded OK:',p)
    except Exception as e:
        print('Load failed for',p,':',repr(e))
        traceback.print_exc()
