"""
OCR Engine using Surya OCR
Handles text extraction from preprocessed images
FIXED: Added NaN error handling for confidence calculations
"""

import logging
import math
from PIL import Image
import numpy as np

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def safe_float(value, default=0.0):
    """
    Safely convert value to float, handling NaN and inf
    
    Args:
        value: Value to convert
        default: Default value if conversion fails
    
    Returns:
        Safe float value
    """
    try:
        result = float(value)
        if math.isnan(result) or math.isinf(result):
            return default
        return result
    except (ValueError, TypeError):
        return default


class OCREngine:
    
    def __init__(self):
        """Initialize Surya OCR models"""
        try:
            from surya.ocr import run_ocr
            from surya.model.detection.segformer import load_model as load_det_model, load_processor as load_det_processor
            from surya.model.recognition.model import load_model as load_rec_model
            from surya.model.recognition.processor import load_processor as load_rec_processor
            
            logger.info("Loading Surya OCR models...")
            
            # Load detection model
            self.det_model = load_det_model()
            self.det_processor = load_det_processor()
            
            # Load recognition model
            self.rec_model = load_rec_model()
            self.rec_processor = load_rec_processor()
            
            # Store the run_ocr function
            self.run_ocr = run_ocr
            
            logger.info("Surya OCR models loaded successfully")
            self.initialized = True
            
        except ImportError as e:
            logger.error(f"Failed to import Surya OCR: {e}")
            logger.error("Please install: pip install surya-ocr")
            self.initialized = False
        except Exception as e:
            logger.error(f"Error initializing OCR: {e}")
            self.initialized = False
    
    def extract_text(self, image_input, languages=['en', 'hi']):
        """
        Extract text from image using Surya OCR
        
        Args:
            image_input: Path to image file or numpy array or PIL Image
            languages: List of language codes (default: ['en', 'hi'] for English and Hindi)
        
        Returns:
            dict: {
                'text': str,  # Full extracted text
                'lines': list,  # List of text lines with bounding boxes
                'confidence': float  # Overall confidence score
            }
        """
        if not self.initialized:
            raise RuntimeError("OCR engine not initialized. Check Surya installation.")
        
        logger.info(f"Extracting text with languages: {languages}")
        
        # Convert input to PIL Image
        if isinstance(image_input, str):
            # File path
            image = Image.open(image_input)
        elif isinstance(image_input, np.ndarray):
            # Numpy array
            image = Image.fromarray(image_input)
        elif isinstance(image_input, Image.Image):
            # Already PIL Image
            image = image_input
        else:
            raise ValueError("image_input must be a file path, numpy array, or PIL Image")
        
        # Convert to RGB if needed
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        try:
            # Run OCR
            predictions = self.run_ocr(
                [image],
                [languages],
                self.det_model,
                self.det_processor,
                self.rec_model,
                self.rec_processor
            )
            
            if not predictions or len(predictions) == 0:
                logger.warning("No text detected in image")
                return {
                    'text': '',
                    'lines': [],
                    'confidence': 0.0
                }
            
            # Extract results
            result = predictions[0]
            
            # Check if text_lines exists and is not empty
            if not hasattr(result, 'text_lines') or not result.text_lines:
                logger.warning("No text lines found in OCR result")
                return {
                    'text': '',
                    'lines': [],
                    'confidence': 0.0
                }
            
            # Combine all text
            full_text = ""
            lines_data = []
            total_confidence = 0.0
            valid_line_count = 0
            
            for text_line in result.text_lines:
                line_text = text_line.text
                full_text += line_text + "\n"
                
                # Get confidence safely
                line_confidence = safe_float(getattr(text_line, 'confidence', 1.0), default=1.0)
                
                lines_data.append({
                    'text': line_text,
                    'bbox': text_line.bbox,
                    'confidence': line_confidence
                })
                
                total_confidence += line_confidence
                valid_line_count += 1
            
            # CRITICAL FIX: Safe average confidence calculation
            if valid_line_count > 0:
                avg_confidence = safe_float(total_confidence / valid_line_count)
            else:
                avg_confidence = 0.0
            
            logger.info(f"Extracted {len(lines_data)} lines with average confidence: {avg_confidence:.2f}")
            
            return {
                'text': full_text.strip(),
                'lines': lines_data,
                'confidence': avg_confidence
            }
        
        except Exception as e:
            logger.error(f"Error during OCR: {e}", exc_info=True)
            # Return safe empty result instead of raising
            return {
                'text': '',
                'lines': [],
                'confidence': 0.0
            }
    
    def extract_text_simple(self, image_input, languages=['en', 'hi']):
        """
        Simple text extraction - returns only the text string

        Args:
            image_input: Path to image file or numpy array or PIL Image
            languages: List of language codes

        Returns:
            str: Extracted text
        """
        result = self.extract_text(image_input, languages)
        return result['text']

    def supports_batch(self):
        """Local OCR doesn't support batch via HTTP."""
        return False


# Fallback to Tesseract if Surya is not available
class TesseractOCR:
    """Fallback OCR using Tesseract"""
    
    def __init__(self):
        try:
            import pytesseract
            self.tesseract = pytesseract
            logger.info("Initialized Tesseract OCR as fallback")
            self.initialized = True
        except ImportError:
            logger.error("Tesseract not available. Install: pip install pytesseract")
            self.initialized = False
    
    def extract_text(self, image_input, languages=['eng', 'hin']):
        """Extract text using Tesseract"""
        if not self.initialized:
            raise RuntimeError("Tesseract not initialized")
        
        # Convert input to PIL Image
        if isinstance(image_input, str):
            image = Image.open(image_input)
        elif isinstance(image_input, np.ndarray):
            image = Image.fromarray(image_input)
        elif isinstance(image_input, Image.Image):
            image = image_input
        else:
            raise ValueError("Invalid image input")
        
        # Tesseract language codes
        lang_code = '+'.join(languages)
        
        try:
            # Extract text
            text = self.tesseract.image_to_string(image, lang=lang_code)
            
            return {
                'text': text.strip(),
                'lines': [],
                'confidence': 0.8  # Tesseract doesn't provide easy confidence
            }
        except Exception as e:
            logger.error(f"Tesseract OCR error: {e}", exc_info=True)
            return {
                'text': '',
                'lines': [],
                'confidence': 0.0
            }
    
    def extract_text_simple(self, image_input, languages=['eng', 'hin']):
        """Simple text extraction"""
        result = self.extract_text(image_input, languages)
        return result['text']

    def supports_batch(self):
        """Tesseract doesn't support batch via HTTP."""
        return False


class RemoteOCREngine:
    """
    Remote OCR using HTTP API (runs on GPU server)
    Sends images to remote Surya OCR service for GPU-accelerated processing
    """

    def __init__(self, server_url, timeout=120):
        import requests
        self.server_url = server_url.rstrip('/')
        self.timeout = timeout
        self.requests = requests
        self.initialized = False

        # Test connection
        try:
            logger.info(f"Connecting to remote OCR server at {self.server_url}...")
            response = requests.get(f"{self.server_url}/api/health", timeout=10)
            if response.status_code == 200:
                health = response.json()
                gpu_status = health.get('gpu', False)
                gpu_name = health.get('gpu_name', 'Unknown')
                if gpu_status:
                    logger.info(f"✓ Connected to remote OCR server (GPU: {gpu_name})")
                else:
                    logger.warning(f"✓ Connected to remote OCR server (WARNING: No GPU detected)")
                self.initialized = True
            else:
                logger.error(f"OCR server returned status {response.status_code}")
                self.initialized = False
        except requests.exceptions.ConnectionError:
            logger.error(f"Cannot connect to OCR server at {server_url} - Connection refused")
            self.initialized = False
        except requests.exceptions.Timeout:
            logger.error(f"Cannot connect to OCR server at {server_url} - Timeout")
            self.initialized = False
        except Exception as e:
            logger.error(f"Cannot connect to OCR server at {server_url}: {e}")
            self.initialized = False

    def extract_text(self, image_input, languages=['en', 'hi']):
        """
        Extract text via remote OCR server

        Args:
            image_input: Path to image file or numpy array or PIL Image
            languages: List of language codes (default: ['en', 'hi'])

        Returns:
            dict: {'text': str, 'lines': list, 'confidence': float}
        """
        import base64
        import io

        if not self.initialized:
            raise RuntimeError("Remote OCR not initialized. Check server connection.")

        # Convert input to PIL Image
        if isinstance(image_input, str):
            image = Image.open(image_input)
        elif isinstance(image_input, np.ndarray):
            image = Image.fromarray(image_input)
        elif isinstance(image_input, Image.Image):
            image = image_input
        else:
            raise ValueError("image_input must be a file path, numpy array, or PIL Image")

        # Convert to RGB if needed
        if image.mode != 'RGB':
            image = image.convert('RGB')

        # Encode image to base64
        buffer = io.BytesIO()
        image.save(buffer, format='PNG', optimize=True)
        image_b64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        image_size_mb = len(buffer.getvalue()) / (1024 * 1024)

        try:
            logger.info(f"Sending image ({image_size_mb:.2f} MB) to remote OCR server...")
            response = self.requests.post(
                f"{self.server_url}/api/ocr",
                json={'image': image_b64, 'languages': languages},
                timeout=self.timeout
            )

            if response.status_code == 200:
                result = response.json()
                num_lines = len(result.get('lines', []))
                confidence = safe_float(result.get('confidence', 0.0))
                logger.info(f"Remote OCR extracted {num_lines} lines (confidence: {confidence:.2f})")
                return {
                    'text': result.get('text', ''),
                    'lines': result.get('lines', []),
                    'confidence': confidence
                }
            else:
                error_msg = response.json().get('error', 'Unknown error') if response.content else 'No response'
                logger.error(f"Remote OCR error ({response.status_code}): {error_msg}")
                return {'text': '', 'lines': [], 'confidence': 0.0}

        except self.requests.exceptions.Timeout:
            logger.error(f"Remote OCR request timed out after {self.timeout}s")
            return {'text': '', 'lines': [], 'confidence': 0.0}
        except Exception as e:
            logger.error(f"Remote OCR request failed: {e}")
            return {'text': '', 'lines': [], 'confidence': 0.0}

    def extract_text_simple(self, image_input, languages=['en', 'hi']):
        """Simple text extraction - returns only the text string"""
        result = self.extract_text(image_input, languages)
        return result['text']

    def extract_text_batch(self, image_inputs, languages=['en', 'hi']):
        """
        Extract text from multiple images in a single batch request.
        More efficient than calling extract_text multiple times.

        Args:
            image_inputs: List of image inputs (paths, numpy arrays, or PIL Images)
            languages: List of language codes (applies to all images)

        Returns:
            list: List of dicts, each with {'text': str, 'lines': list, 'confidence': float}
        """
        import base64
        import io

        if not self.initialized:
            raise RuntimeError("Remote OCR not initialized. Check server connection.")

        if not image_inputs:
            return []

        # Convert all images to base64
        images_b64 = []
        total_size_mb = 0

        for idx, image_input in enumerate(image_inputs):
            # Convert input to PIL Image
            if isinstance(image_input, str):
                image = Image.open(image_input)
            elif isinstance(image_input, np.ndarray):
                image = Image.fromarray(image_input)
            elif isinstance(image_input, Image.Image):
                image = image_input
            else:
                logger.warning(f"Image {idx}: Invalid input type, skipping")
                continue

            # Convert to RGB if needed
            if image.mode != 'RGB':
                image = image.convert('RGB')

            # Encode to base64
            buffer = io.BytesIO()
            image.save(buffer, format='PNG', optimize=True)
            img_b64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
            images_b64.append(img_b64)
            total_size_mb += len(buffer.getvalue()) / (1024 * 1024)
            buffer.close()

        if not images_b64:
            return []

        try:
            logger.info(f"Sending batch of {len(images_b64)} images ({total_size_mb:.2f} MB) to remote OCR server...")

            # Use longer timeout for batch (30 sec per image)
            batch_timeout = max(self.timeout, len(images_b64) * 30)

            response = self.requests.post(
                f"{self.server_url}/api/ocr/batch",
                json={'images': images_b64, 'languages': languages},
                timeout=batch_timeout
            )

            if response.status_code == 200:
                data = response.json()
                results = data.get('results', [])
                processing_time = data.get('processing_time_ms', 0)

                logger.info(f"Batch OCR completed: {len(results)} images in {processing_time}ms")

                # Normalize results
                normalized_results = []
                for r in results:
                    normalized_results.append({
                        'text': r.get('text', ''),
                        'lines': r.get('lines', []),
                        'confidence': safe_float(r.get('confidence', 0.0))
                    })

                return normalized_results
            else:
                error_msg = response.json().get('error', 'Unknown error') if response.content else 'No response'
                logger.error(f"Batch OCR error ({response.status_code}): {error_msg}")
                # Return empty results for each image
                return [{'text': '', 'lines': [], 'confidence': 0.0} for _ in image_inputs]

        except self.requests.exceptions.Timeout:
            logger.error(f"Batch OCR request timed out")
            return [{'text': '', 'lines': [], 'confidence': 0.0} for _ in image_inputs]
        except Exception as e:
            logger.error(f"Batch OCR request failed: {e}")
            return [{'text': '', 'lines': [], 'confidence': 0.0} for _ in image_inputs]

    def supports_batch(self):
        """Check if the OCR engine supports batch processing."""
        return True


def get_ocr_engine(prefer_surya=True, force_local=False):
    """
    Get the best available OCR engine

    Priority (unless force_local=True):
    1. Remote OCR server (GPU accelerated) - if OCR_SERVER_URL is configured
    2. Local Surya OCR (CPU) - if prefer_surya=True
    3. Tesseract (fallback)

    Args:
        prefer_surya: If True, tries Surya before Tesseract for local OCR
        force_local: If True, skip remote OCR even if configured

    Returns:
        OCR engine instance
    """
    # Import config here to avoid circular imports
    try:
        from config import OCR_SERVER_URL, OCR_TIMEOUT
    except ImportError:
        OCR_SERVER_URL = ""
        OCR_TIMEOUT = 120

    # Try remote OCR first (GPU accelerated) unless forced local
    if OCR_SERVER_URL and not force_local:
        try:
            engine = RemoteOCREngine(OCR_SERVER_URL, OCR_TIMEOUT)
            if engine.initialized:
                logger.info("Using REMOTE Surya OCR engine (GPU accelerated)")
                return engine
            else:
                logger.warning("Remote OCR server not available, falling back to local...")
        except Exception as e:
            logger.warning(f"Remote OCR not available: {e}, falling back to local...")

    # Try local Surya OCR
    if prefer_surya:
        try:
            engine = OCREngine()
            if engine.initialized:
                logger.info("Using LOCAL Surya OCR engine (CPU)")
                return engine
        except Exception as e:
            logger.warning(f"Could not initialize local Surya: {e}")

    # Fallback to Tesseract
    logger.warning("Using Tesseract OCR as fallback")
    return TesseractOCR()


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        image_path = sys.argv[1]
        
        print(f"Extracting text from {image_path}...")
        
        ocr = get_ocr_engine()
        result = ocr.extract_text(image_path)
        
        print("\n=== EXTRACTED TEXT ===")
        print(result['text'])
        print(f"\n=== Confidence: {result['confidence']:.2f} ===")
        print(f"=== Lines extracted: {len(result['lines'])} ===")
    else:
        print("Usage: python ocr_engine.py <image_path>")