"""Test PR classification with the actual text from the documents."""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.document_classifier import DocumentProcessor

# Test cases from actual documents
test_cases = [
    ("PV.txt", "DEPOT DE PLAINTE | Date de dépét de plainte: 01/10/2025 CONTRE X"),
    ("Procès verbal.txt", "PROCES-VERBAL L'an deux mil vingt cing"),
    ("PV iPhone 16.txt", "DEPOT DE PLAINTE | Date de dépét de plainte"),
    ("Test lowercase", "depot de plainte contre x"),
    ("Test with accents", "dépôt de plainte"),
    ("Test proces-verbal", "procès-verbal du 01/01/2025"),
    ("Test PROCES-VERBAL", "PROCES-VERBAL"),
    ("Test compte rendu", "compte rendu d'infraction"),
    ("Test recepisse", "recepisse de declaration"),
    ("Test récépissé", "récépissé de déclaration"),
]

dp = DocumentProcessor()

print("\n" + "="*80)
print("PR CLASSIFICATION TEST")
print("="*80 + "\n")

for name, text in test_cases:
    result = dp.process_text(text)
    status = "✓" if result == "PR" else "✗"
    print(f"{status} {name:30s} -> {result or 'unclassified':15s} | {text[:50]}")

print("\n" + "="*80 + "\n")
