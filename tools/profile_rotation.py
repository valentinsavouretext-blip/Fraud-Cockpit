"""Deep dive into rotation performance."""

import sys
import time
from pathlib import Path
from PIL import Image
import pytesseract
from pytesseract import Output
from PIL import ImageOps

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

def test_rotation_logic(image_path):
    """Test rotation logic with detailed timing."""
    print(f"\n{'='*80}")
    print(f"Testing: {Path(image_path).name}")
    print(f"{'='*80}\n")
    
    img = Image.open(image_path)
    original_size = img.size
    print(f"Original size: {original_size[0]}x{original_size[1]}")
    
    # Test with downscaling
    MAX_DIM = 2000
    max_dim = max(original_size)
    if max_dim > MAX_DIM:
        scale = MAX_DIM / max_dim
        new_size = (int(original_size[0] * scale), int(original_size[1] * scale))
        img = img.resize(new_size, Image.Resampling.LANCZOS)
        print(f"Resized to: {img.size[0]}x{img.size[1]}")
    
    total_start = time.time()
    candidates = []
    
    for i, angle in enumerate([0, 90, 270]):
        print(f"\n--- Rotation {angle}° ---")
        rot_start = time.time()
        
        if angle == 0:
            im = img.copy()
        else:
            im = img.copy().rotate(angle, expand=True)
        
        # EXIF transpose
        try:
            im = ImageOps.exif_transpose(im)
        except:
            pass
        
        # Get confidence data
        conf_start = time.time()
        data = pytesseract.image_to_data(im, lang='fra+eng', output_type=Output.DICT)
        conf_time = time.time() - conf_start
        
        confs = []
        for c in data.get('conf', []):
            try:
                val = int(float(c))
            except:
                continue
            if val >= 0:
                confs.append(val)
        
        total_conf = sum(confs) if confs else 0
        avg_conf = total_conf / len(confs) if confs else 0
        
        # Get text
        text_start = time.time()
        text = pytesseract.image_to_string(im, lang='fra+eng')
        text_time = time.time() - text_start
        
        rot_total = time.time() - rot_start
        
        candidates.append((total_conf, avg_conf, text.strip()))
        
        print(f"  Confidence data: {conf_time:.2f}s")
        print(f"  Text extraction: {text_time:.2f}s")
        print(f"  Total: {rot_total:.2f}s")
        print(f"  Avg confidence: {avg_conf:.1f}")
        print(f"  Text length: {len(text.strip())} chars")
        
        # Smart rotation check
        if i == 0 and avg_conf >= 60:
            print(f"\n  ⚡ SMART ROTATION: Confidence {avg_conf:.1f} >= 60, would skip remaining rotations")
            skipped_time = rot_total * 2  # Estimate time saved
            print(f"  ⚡ Estimated time saved: {skipped_time:.2f}s")
    
    total_time = time.time() - total_start
    
    best = max(candidates, key=lambda t: t[0])
    best_idx = candidates.index(best)
    
    print(f"\n{'='*80}")
    print(f"TOTAL OCR TIME: {total_time:.2f}s")
    print(f"Best rotation: {[0, 90, 270][best_idx]}° (confidence: {best[1]:.1f})")
    print(f"{'='*80}\n")
    
    return total_time

def main():
    """Test multiple image types."""
    test_files = [
        'Test-run/attachments/BM.jpg',
        'Test-run/attachments/image4 (11).jpeg',
        'Test-run/attachments/IMG_0020.jpeg'
    ]
    
    print(f"\n{'#'*80}")
    print(f"# ROTATION PERFORMANCE TEST")
    print(f"{'#'*80}")
    
    for filepath in test_files:
        if Path(filepath).exists():
            test_rotation_logic(filepath)
        else:
            print(f"File not found: {filepath}")

if __name__ == '__main__':
    main()
