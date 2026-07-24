import ctypes, traceback, os
candidates=[
    r"C:\Program Files\Git\mingw64\bin",
    r"C:\Program Files\Tesseract-OCR",
    r"C:\Users\firstname.lastname\AppData\Local\Programs\Python\Python314\Lib\site-packages\pyzbar"
]
lib = r"C:\Users\firstname.lastname\AppData\Local\Programs\Python\Python314\Lib\site-packages\pyzbar\libzbar-64.dll"
print('Trying to load', lib)
for d in candidates:
    try:
        print('\nAdding dll directory',d)
        os.add_dll_directory(d)
    except Exception as e:
        print('add_dll_directory failed:',e)
    try:
        ctypes.WinDLL(lib)
        print('Loaded OK after adding',d)
        break
    except Exception as e:
        print('Still failed after adding',d,':',repr(e))
        traceback.print_exc()
print('\nDone')
