# Automated Document Processing System

## Project Structure

```
Automation-Test/
├── src/                     # Source code and web files
│   ├── login.html          # Login page for testing
│   └── order.html          # Order page for testing
│
├── data/                    # All data files
│   ├── test_files/         # Files to be uploaded/processed
│   └── downloaded_files/   # Files downloaded by the system
│
├── tools/                   # Utility scripts
│   ├── text_recognition.py # OCR and document classification
│   ├── barcode_test.py     # Barcode detection testing
│   └── dll_check.py        # DLL dependency checker
│
├── Doc-Classification/      # Document classification logic
│   ├── Test/               # Classification test files
│   └── run_test.py         # Test runner
│
└── Extensions/             # Required external dependencies
    ├── poppler/            # PDF processing
    └── ZBar/               # Barcode processing

```

## Usage

1. **Testing Files**
   - Place files to be processed in `data/test_files/`
   - Downloaded files will appear in `data/downloaded_files/`

2. **Running Tests**
   ```bash
   # Start the test server
   python -m http.server 8000

   # Run the attachment downloader
   python attachment_downloader_playwright.py

   # Run document classification
   python Doc-Classification/run_test.py
   ```

3. **Document Classification**
   - The system currently classifies:
     - Proof of Delivery (POD) documents
     - Additional classifications can be added in text_recognition.py

## Dependencies

- Python 3.14+
- Playwright
- Tesseract OCR
- ZBar (for barcode reading)
- Pillow (for image processing)