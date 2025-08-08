import pytesseract
from PIL import Image
import io
import base64
import os

class OCRProcessor:
    def __init__(self):
        # Set tesseract path for Windows
        if os.name == 'nt':  # Windows
            possible_paths = [
                r'C:\Users\wannerkar.k_isteer\AppData\Local\Programs\Tesseract-OCR\tesseract.exe',
              
            ]
            
            try:
                import subprocess
                result = subprocess.run(['where', 'tesseract'], capture_output=True, text=True)
                if result.returncode == 0:
                    pytesseract.pytesseract.tesseract_cmd = result.stdout.strip().split('\n')[0]
                    return
            except:
                pass

            for path in possible_paths:
                if os.path.exists(path):
                    pytesseract.pytesseract.tesseract_cmd = path
                    return

            # Default manual path (if above fails)
            manual_path = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
            pytesseract.pytesseract.tesseract_cmd = manual_path

    def extract_text_from_image(self, image_data):
        """Extract text from base64 or byte image"""
        try:
            if not image_data:
                return "No image data provided"

            if isinstance(image_data, str) and image_data.startswith('data:image'):
                image_data = image_data.split(',')[1]
                try:
                    image_data = base64.b64decode(image_data)
                except Exception as e:
                    return f"Invalid base64 image data: {str(e)}"

            try:
                image = Image.open(io.BytesIO(image_data))
            except Exception as e:
                return f"Cannot open image: {str(e)}"

            if image.mode in ('RGBA', 'LA', 'P'):
                image = image.convert('RGB')

            try:
                pytesseract.get_tesseract_version()

                configs = [r'--psm 3', r'--psm 6', r'--psm 8', r'--psm 13']
                best_text = ""

                for config in configs:
                    try:
                        text = pytesseract.image_to_string(image, config=config).strip()
                        clean_text = ''.join(c for c in text if c.isalnum() or c.isspace() or c in '.,!?;:')
                        if len(clean_text) > len(best_text) and any(c.isalpha() for c in clean_text):
                            best_text = clean_text
                    except:
                        continue

                if not best_text or len(best_text.strip()) < 3:
                    return "No readable text detected in image"
                return best_text.strip()

            except pytesseract.TesseractNotFoundError:
                return f"Tesseract not found at: {pytesseract.pytesseract.tesseract_cmd}. Please check installation path."
            except Exception as e:
                return f"OCR processing failed: {str(e)}"

        except Exception as e:
            return f"Image analysis error: {str(e)}"

    def extract_text_from_file(self, image_path):
        """Extract text from image file"""
        try:
            if not os.path.exists(image_path):
                return "Image file not found"

            image = Image.open(image_path)

            if image.mode != 'RGB':
                image = image.convert('RGB')

            custom_config = r'--oem 3 --psm 6'
            extracted_text = pytesseract.image_to_string(image, config=custom_config)

            if not extracted_text.strip():
                return "No text found in image"

            return extracted_text.strip()

        except Exception as e:
            return f"OCR Error: {str(e)}"


# Create OCR instance
def create_ocr_processor():
    return OCRProcessor()


def test_ocr_setup():
    """Test OCR setup without requiring specific image files"""
    try:
        ocr = OCRProcessor()
        pytesseract.get_tesseract_version()
        return "OCR setup successful - ready for dynamic image uploads"
    except Exception as e:
        return f"OCR setup failed: {str(e)}"