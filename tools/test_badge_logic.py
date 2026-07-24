"""Test the badge rendering logic in JavaScript."""

test_cases = [
    {
        'name': 'Without certification',
        'file': {'name': 'PV.pdf', 'ext': '.pdf', 'certified': False},
        'expected': 'Badge should NOT appear'
    },
    {
        'name': 'With certification',
        'file': {'name': 'PV_signed.pdf', 'ext': '.pdf', 'certified': True},
        'expected': 'Green CERTIFIED badge should appear'
    },
    {
        'name': 'No certified flag (non-PR)',
        'file': {'name': 'document.pdf', 'ext': '.pdf'},
        'expected': 'Badge should NOT appear (no certified key)'
    },
]

print("\n" + "="*80)
print("BADGE LOGIC TEST")
print("="*80 + "\n")

for test in test_cases:
    f = test['file']
    print(f"Test: {test['name']}")
    print(f"  File: {f}")
    
    # Simulate the JavaScript logic
    has_certified = 'certified' in f
    is_certified = f.get('certified', False)
    
    if has_certified and is_certified:
        print(f"  Result: ✓ BADGE WILL SHOW (certified={is_certified})")
    else:
        print(f"  Result: ✗ Badge will NOT show")
        if not has_certified:
            print(f"          (certified key not present)")
        else:
            print(f"          (certified={is_certified})")
    
    print(f"  Expected: {test['expected']}")
    print()

print("="*80)
print("\nConclusion:")
print("- The badge appears ONLY when 'certified' key exists AND value is True")
print("- Non-PR documents don't get the 'certified' key at all")
print("- PR PDF documents get 'certified: true/false' based on PDF analysis")
print("="*80 + "\n")
