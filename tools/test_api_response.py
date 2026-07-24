"""Check what the API returns for certification flags."""

import sys
from pathlib import Path
import json

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.order_server import build_order_index

print("\n" + "="*80)
print("API RESPONSE TEST - Checking for 'certified' flag")
print("="*80 + "\n")

# Build index for Order_12345
idx = build_order_index('12345')

if idx is None:
    print("Order not found")
else:
    # Pretty print the structure, focusing on PR category
    for category, files in idx['categories'].items():
        print(f"\n{category}:")
        print("-" * 80)
        for f in files[:2]:  # Show first 2 files per category
            print(f"  File: {f['name']}")
            print(f"    ext: {f['ext']}")
            print(f"    has 'certified' key: {'certified' in f}")
            if 'certified' in f:
                print(f"    certified value: {f['certified']}")
            print()
