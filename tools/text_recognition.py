from PIL import Image
import pytesseract
import os
import re

# Define document classification criteria
DOCUMENT_TYPES = {
    'POD': {
        'english': ['proof of delivery'],
        'french': ['preuve de livraison']
    }
}

# Define keywords for delivery-related terms in both English and French
DELIVERY_KEYWORDS = {
    'english': [
        'tracking', 'shipment', 'delivery', 'package', 'parcel',
        'shipped', 'courier', 'post', 'mail', 'express',
        'shipping address', 'recipient', 'sender', 'reference',
        'postal code', 'zip code'
    ],
    'french': [
        'livraison', 'colis', 'expédition', 'envoi', 'transporteur',
        'chronopost', 'colissimo', 'la poste', 'destinataire', 'expéditeur',
        'adresse de livraison', 'numéro de suivi', 'référence',
        'code postal', 'boîte postale', 'bp', 'numéro de colis',
        'port payé', 'point relais', 'bureau de poste',
        'recommandé', 'prioritaire', 'express'
    ]
}

def extract_tracking_number(text):
    """
    Try to extract tracking numbers based on common formats.
    Looks for:
    - 10-15 digit numbers
    - Alphanumeric codes with 8-15 characters
    """
    # Common tracking number patterns
    patterns = [
        r'\b[A-Z]{2}\d{9}[A-Z]{2}\b',  # Format like: XX123456789YY
        r'\b\d{10,15}\b',               # Pure numeric 10-15 digits
        r'\b[A-Z0-9]{8,15}\b',          # Alphanumeric 8-15 chars
        r'\b[A-Z]{2}[0-9]{6}[A-Z]{2}\b' # Format like: XX123456YY
    ]
    
    found_numbers = []
    for pattern in patterns:
        matches = re.finditer(pattern, text, re.IGNORECASE)
        found_numbers.extend([match.group() for match in matches])
    
    return found_numbers

def analyze_text(text):
    """Analyze text for delivery-related information and classify document"""
    if not text:
        return None
    
    results = {
        'tracking_numbers': [],
        'keywords_found': {
            'english': [],
            'french': []
        },
        'document_type': None,
        'full_text': text
    }
    
    # Look for tracking numbers
    tracking_numbers = extract_tracking_number(text)
    if tracking_numbers:
        results['tracking_numbers'] = tracking_numbers
    
    # Look for delivery-related keywords
    text_lower = text.lower()
    for lang, keywords in DELIVERY_KEYWORDS.items():
        for keyword in keywords:
            if keyword.lower() in text_lower:
                results['keywords_found'][lang].append(keyword)
    
    # Classify document based on specific keywords
    for doc_type, criteria in DOCUMENT_TYPES.items():
        for lang, keywords in criteria.items():
            for keyword in keywords:
                if keyword.lower() in text_lower:
                    results['document_type'] = doc_type
                    return results
    
    return results

def read_text_and_analyze(image_path):
    try:
        # Use Tesseract to extract text
        img = Image.open(image_path)
        text = pytesseract.image_to_string(img, lang='fra+eng')  # Use both French and English language models
        
        # Analyze the extracted text
        results = analyze_text(text)
        return results
        
    except Exception as e:
        print(f"Error processing {image_path}: {e}")
        return None

def main():
    # Test directory path
    test_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'Test-run', '12345_attachments')
    
    if not os.path.exists(test_dir):
        print(f"Test directory not found: {test_dir}")
        return
    
    # Process all image files in the directory
    for filename in os.listdir(test_dir):
        if filename.lower().endswith(('.png', '.jpg', '.jpeg', '.tiff', '.bmp')):
            image_path = os.path.join(test_dir, filename)
            print(f"\nProcessing {filename}:")
            
            results = read_text_and_analyze(image_path)
            if results:
                print("Analysis Results:")
                
                # Show document classification if found
                if results['document_type']:
                    print(f"Document Type: {results['document_type']}")
                else:
                    print("Document Type: Unclassified")
                
                if results['tracking_numbers']:
                    print(f"Tracking Numbers Found: {', '.join(results['tracking_numbers'])}")
                
                if results['keywords_found']['english']:
                    print(f"English Keywords Found: {', '.join(results['keywords_found']['english'])}")
                
                if results['keywords_found']['french']:
                    print(f"French Keywords Found: {', '.join(results['keywords_found']['french'])}")
                
                if not any(results['keywords_found'].values()) and not results['tracking_numbers']:
                    print("No delivery-related information found")
                
                print("\nFull Text Found:")
                print(results['full_text'])
            else:
                print("No text could be extracted")

if __name__ == "__main__":
    main()