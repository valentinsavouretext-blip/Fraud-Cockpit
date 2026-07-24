from PIL import Image
import pytesseract
from pylibdmtx.pylibdmtx import decode
import os

def read_barcode(image_path):
    # Try to read Data Matrix codes using pylibdmtx
    try:
        img = Image.open(image_path)
        decoded_objects = decode(img)
        if decoded_objects:
            return [obj.data.decode('utf-8') for obj in decoded_objects]
    except Exception as e:
        print(f"Error reading Data Matrix: {e}")
    
    # If no barcode found, try OCR in case it's a human-readable code
    try:
        text = pytesseract.image_to_string(img)
        return [text.strip()] if text.strip() else []
    except Exception as e:
        print(f"Error reading text: {e}")
    
    return []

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
            results = read_barcode(image_path)
            if results:
                print(f"Found codes/text: {results}")
            else:
                print("No codes or text found")

if __name__ == "__main__":
    main()