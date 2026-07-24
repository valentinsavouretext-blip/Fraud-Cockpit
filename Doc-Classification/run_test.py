"""Runner to execute the classification logic in Doc-Classification/Test on files in Test-run/12345_attachments.

This script dynamically loads the Test file (which contains classify_file) and runs it on each supported file in the target folder.
"""
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEST_MODULE_PATH = ROOT / 'Doc-Classification' / 'Test'
TARGET_DIR = ROOT / 'Test-run' / '12345_attachments'

if not TEST_MODULE_PATH.exists():
    print(f"Test module not found at {TEST_MODULE_PATH}")
    sys.exit(1)

# Use runpy to execute the Test file and capture its globals
try:
    module_globals = runpy.run_path(str(TEST_MODULE_PATH))
except Exception as e:
    print('Failed to execute Test module:', e)
    sys.exit(2)

if 'classify_file' not in module_globals:
    print('The Test module does not define classify_file(path)')
    sys.exit(3)

classify = module_globals['classify_file']

if not TARGET_DIR.exists():
    print(f"Target folder not found: {TARGET_DIR}")
    sys.exit(4)

files = [p for p in TARGET_DIR.iterdir() if p.is_file()]
if not files:
    print('No files found in', TARGET_DIR)
    sys.exit(0)

print(f'Found {len(files)} files in {TARGET_DIR}. Running classification...')

for p in sorted(files):
    print('\n---')
    print('File:', p.name)
    try:
        cls, score = classify(str(p))
        print(f'Result: {cls} (confidence={score:.2f})')
    except Exception as e:
        print('Classification failed:', e)

print('\nDone.')
