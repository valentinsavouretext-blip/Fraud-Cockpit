# Document Classification Keywords

This file lists all the keywords and patterns used for document classification in the system, along with their associated categories.

---

## Performance Optimizations

The classifier includes several optimizations for speed:

1. **Parallel Processing**: Uses all CPU cores minus one for simultaneous document processing
2. **OCR Caching**: Reuses OCR results from .txt sidecar files if the source file hasn't changed
3. **Smart Rotation**: Only tries multiple rotations (0°, 90°, 270°) if initial confidence is low (<60)
4. **First Page Only**: PDFs are processed on the first page only
5. **Image Downscaling**: Large images are resized to max 2000px for faster OCR

These optimizations can reduce processing time from ~4 minutes to under 1 minute for typical orders.

---

## POD (Proof of Delivery)
- **English:**
  - `proof of delivery`
- **French:**
  - `preuve de livraison`

---

## POH (Proof of Handover / Proof of Deposit)
- **English:**
  - `drop-off receipt`
- **French:**
  - `preuve de dépôt`
  - Regex pattern: `pr[eo]uve\s+de\s+d[eé]p[oô]t` (matches OCR variations like "prouve de depot", "preuve de depot", "prouve de dépôt", etc.)

---

## Label
- **Chronopost:**
  - Must contain all:
    - `MAR`
    - `CLA INT`
    - `date d'impression` (regex: `date\s+d\s*'?\s*impression`)
- **UPS:**
  - `UPS standard`
- **DHL:**
  - `(J)` (in PDF text)

---

## PR (Procès-Verbal / Police Reports)
- **French:**
  - `procès-verbal` / `proces-verbal` / `PROCES-VERBAL` (with or without accents, with hyphen or space)
  - `depot de plainte` / `dépôt de plainte` / `DEPOT DE PLAINTE` (with or without accents)
  - `recepisse de declaration` / `récépissé de déclaration` (with or without accents)
  - `compte rendu`
  - Regex pattern: `procès[\s-]*verbal`, `dépôt\s+de\s+plainte`, etc. (handles accent and spacing variations)

---

## Notes
- **POH and Label** can overlap for Colissimo: `preuve de dépôt` classifies as POH.
- **Regex patterns** are used to handle OCR errors and variations in accents/spacing.
- **Order of classification:**
  1. POD
  2. POH
  3. Label
  4. Unclassified (if none match)

---

## How to Update
- To add new keywords or patterns, edit `src/document_classifier.py` and update the `DOCUMENT_TYPES` dictionary and/or the `process_text` method.
- For OCR variations, add regex patterns to match common errors.

---

_Last updated: November 18, 2025_
