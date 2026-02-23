"""
Main Flask Application - LLM-ONLY VERSION
Document Extraction System using Ollama LLM for all field extraction.
No regex extraction - LLM handles all fields.

Pipeline:
  Stage 1: Preprocessing
  Stage 2: OCR (Surya)
  Stage 3: Classification + LLM Extraction
  Stage 4: Output
"""

from flask import Flask, request, render_template, jsonify, send_file
import os
import logging
import math
import json
from datetime import datetime
from werkzeug.utils import secure_filename

# Import our modules
from preprocessing import ImagePreprocessor
from ocr_engine import get_ocr_engine
from field_extractor import DocumentClassifier
from llm_processor import LLMProcessor
from utils import (
    FileManager, pdf_to_images, is_pdf, is_image,
    create_output_package, format_extraction_result
)

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['OUTPUT_FOLDER'] = 'outputs'

# Initialize file manager
file_manager = FileManager('.')

# Initialize processing components
preprocessor = ImagePreprocessor()
ocr_engine = get_ocr_engine(prefer_surya=True)
classifier = DocumentClassifier()
llm_processor = LLMProcessor()

# Allowed file extensions
ALLOWED_EXTENSIONS = {'pdf', 'jpg', 'jpeg', 'png', 'bmp', 'tiff'}


def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def clean_for_json(data):
    """
    Recursively clean data structure to ensure JSON serialization safety.
    Replaces NaN, inf, and other problematic values.
    """
    if isinstance(data, dict):
        return {key: clean_for_json(value) for key, value in data.items()}
    elif isinstance(data, list):
        return [clean_for_json(item) for item in data]
    elif isinstance(data, float):
        if math.isnan(data) or math.isinf(data):
            return 0.0
        return data
    elif data is None:
        return None
    else:
        return data


class DocumentProcessor:
    """
    Main document processing pipeline - LLM-ONLY VERSION.

    Pipeline:
      Stage 1: Preprocessing
      Stage 2: OCR (Surya)
      Stage 3: Classification + LLM Extraction
      Stage 4: Output
    """

    def __init__(self):
        self.preprocessor = preprocessor
        self.ocr_engine = ocr_engine
        self.classifier = classifier
        self.llm_processor = llm_processor

    def process_image(self, image_path, use_preprocessing=True):
        """
        Process a single image through the complete pipeline.

        Args:
            image_path: Path to image file
            use_preprocessing: Whether to apply preprocessing

        Returns:
            dict: Processing results
        """
        logger.info(f"Processing image: {image_path}")

        results = {
            'success': False,
            'timestamp': datetime.now().isoformat(),
            'input_file': image_path,
            'stages': {}
        }

        try:
            # ================================================================
            # STAGE 1: Preprocessing
            # ================================================================
            if use_preprocessing:
                logger.info("STAGE 1: Preprocessing")
                try:
                    preprocessed_path = file_manager.get_temp_path("preprocessed.jpg")
                    preprocessed_img = self.preprocessor.preprocess(image_path)
                    self.preprocessor.save_image(preprocessed_img, preprocessed_path)
                    results['stages']['preprocessing'] = {
                        'completed': True,
                        'output_path': preprocessed_path
                    }
                    image_for_ocr = preprocessed_path
                except Exception as e:
                    logger.warning(f"Preprocessing failed: {e}. Using original image.")
                    image_for_ocr = image_path
                    results['stages']['preprocessing'] = {
                        'completed': False,
                        'error': str(e),
                        'fallback': 'Using original image'
                    }
            else:
                image_for_ocr = image_path
                results['stages']['preprocessing'] = {'completed': False, 'skipped': True}

            # ================================================================
            # STAGE 2: OCR
            # ================================================================
            logger.info("STAGE 2: OCR Extraction")
            try:
                ocr_result = self.ocr_engine.extract_text(image_for_ocr)
                ocr_text = ocr_result.get('text', '')
                ocr_confidence = ocr_result.get('confidence', 0.0)

                # Validate OCR result
                if not ocr_text or len(ocr_text.strip()) < 10:
                    results['error'] = 'Insufficient text extracted from image (less than 10 characters)'
                    results['stages']['ocr'] = {
                        'completed': False,
                        'text_length': len(ocr_text) if ocr_text else 0,
                        'error': 'Insufficient text extracted'
                    }
                    return results

                results['stages']['ocr'] = {
                    'completed': True,
                    'text_length': len(ocr_text),
                    'confidence': float(ocr_confidence) if not math.isnan(ocr_confidence) else 0.0,
                    'extracted_text': ocr_text
                }

            except Exception as e:
                logger.error(f"OCR extraction failed: {e}", exc_info=True)
                results['error'] = f'OCR extraction failed: {str(e)}'
                results['stages']['ocr'] = {
                    'completed': False,
                    'error': str(e)
                }
                return results

            # ================================================================
            # STAGE 3: Classification + LLM Extraction
            # ================================================================
            logger.info("STAGE 3: Classification + LLM Extraction")

            # First, classify the document using keyword matching (fast)
            classification_result = self.classifier.process_document(ocr_text)
            doc_type = classification_result.get('document_type')
            classification_confidence = classification_result.get('classification_confidence', 0.0)

            logger.info(f"Document classified as: {doc_type} (confidence: {classification_confidence:.2f})")

            # Check if LLM is available
            if not self.llm_processor.available:
                logger.error("LLM not available - cannot extract fields")
                results['error'] = 'LLM (Ollama) is not available. Please start Ollama service.'
                results['stages']['extraction'] = {
                    'completed': False,
                    'classification': {
                        'document_type': doc_type,
                        'confidence': classification_confidence
                    },
                    'llm_available': False,
                    'error': 'LLM not available'
                }
                return results

            # Use LLM for field extraction
            try:
                llm_result = self.llm_processor.process_document(ocr_text, doc_type)

                if llm_result.get('success', False):
                    final_result = llm_result
                    results['stages']['extraction'] = {
                        'completed': True,
                        'classification': {
                            'document_type': doc_type,
                            'confidence': classification_confidence
                        },
                        'llm_extraction': {
                            'completed': True,
                            'fields_extracted': len([v for v in llm_result.get('fields', {}).values() if v]),
                            'field_validation_passed': llm_result.get('field_validation_passed', False)
                        }
                    }
                else:
                    logger.error(f"LLM extraction failed: {llm_result.get('error')}")
                    results['error'] = f"LLM extraction failed: {llm_result.get('error')}"
                    results['stages']['extraction'] = {
                        'completed': False,
                        'classification': {
                            'document_type': doc_type,
                            'confidence': classification_confidence
                        },
                        'llm_extraction': {
                            'completed': False,
                            'error': llm_result.get('error')
                        }
                    }
                    return results

            except Exception as e:
                logger.error(f"LLM extraction crashed: {e}", exc_info=True)
                results['error'] = f'LLM extraction failed: {str(e)}'
                results['stages']['extraction'] = {
                    'completed': False,
                    'classification': {
                        'document_type': doc_type,
                        'confidence': classification_confidence
                    },
                    'llm_extraction': {
                        'completed': False,
                        'error': str(e)
                    }
                }
                return results

            # ================================================================
            # STAGE 4: Output Generation
            # ================================================================
            logger.info("STAGE 4: Output Generation")

            # Get all values with safe defaults
            doc_type = final_result.get('document_type')
            fields = final_result.get('fields', {})
            overall_conf = final_result.get('overall_confidence', 0.0)

            # Build final results
            results['success'] = True
            results['document_type'] = doc_type
            results['fields'] = fields
            results['classification_confidence'] = float(classification_confidence) if not math.isnan(classification_confidence) else 0.0
            results['overall_confidence'] = float(overall_conf) if not math.isnan(overall_conf) else 0.0
            results['llm_processed'] = True
            results['is_multi_entry'] = final_result.get('is_multi_entry', False)

            logger.info("Processing completed successfully")

            # Final safety check - clean entire results structure
            results = clean_for_json(results)

            return results

        except Exception as e:
            logger.error(f"Unexpected error during processing: {e}", exc_info=True)
            results['error'] = str(e)
            results['success'] = False
            return clean_for_json(results)

    def process_pdf(self, pdf_path, use_preprocessing=True):
        """
        Process PDF document (may have multiple pages).

        Args:
            pdf_path: Path to PDF file
            use_preprocessing: Whether to apply preprocessing

        Returns:
            dict: Processing results for all pages
        """
        logger.info(f"Processing PDF: {pdf_path}")

        try:
            # Convert PDF to images
            temp_dir = file_manager.temp_dir
            images = pdf_to_images(pdf_path, output_dir=str(temp_dir))

            results = {
                'success': True,
                'pdf_path': pdf_path,
                'total_pages': len(images),
                'pages': []
            }

            # Process each page
            for idx, img_path in enumerate(images):
                logger.info(f"Processing page {idx + 1}/{len(images)}")
                page_result = self.process_image(img_path, use_preprocessing)
                page_result['page_number'] = idx + 1
                results['pages'].append(page_result)

            return clean_for_json(results)

        except Exception as e:
            logger.error(f"Error processing PDF: {e}", exc_info=True)
            return clean_for_json({
                'success': False,
                'error': str(e),
                'pdf_path': pdf_path
            })

    def process_file(self, file_path, use_preprocessing=True):
        """
        Process any supported file (image or PDF).

        Args:
            file_path: Path to file
            use_preprocessing: Whether to apply preprocessing

        Returns:
            dict: Processing results
        """
        if is_pdf(file_path):
            return self.process_pdf(file_path, use_preprocessing)
        elif is_image(file_path):
            return self.process_image(file_path, use_preprocessing)
        else:
            return clean_for_json({
                'success': False,
                'error': f'Unsupported file type: {file_path}'
            })


# Initialize document processor
doc_processor = DocumentProcessor()


# Custom JSON encoder for safe serialization
class SafeJSONEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, float):
            if math.isnan(obj) or math.isinf(obj):
                return 0.0
        return super().default(obj)


# =============================================================================
# FLASK ROUTES
# =============================================================================

@app.route('/')
def index():
    """Main page"""
    return render_template('index.html')


@app.route('/api/upload', methods=['POST'])
def upload_file():
    """Handle file upload"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400

    file = request.files['file']

    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    if not allowed_file(file.filename):
        return jsonify({'error': 'File type not allowed'}), 400

    try:
        # Save uploaded file
        filename = secure_filename(file.filename)
        filepath = file_manager.save_upload(file, filename)

        return jsonify({
            'success': True,
            'filename': filename,
            'filepath': filepath
        })
    except Exception as e:
        logger.error(f"Upload error: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@app.route('/api/process', methods=['POST'])
def process_document():
    """Process uploaded document"""
    data = request.json

    if not data or 'filepath' not in data:
        return jsonify({'error': 'No filepath provided'}), 400

    filepath = data['filepath']
    use_preprocessing = data.get('preprocessing', True)

    if not os.path.exists(filepath):
        return jsonify({'error': 'File not found'}), 404

    try:
        # Process document (LLM extraction is always used)
        results = doc_processor.process_file(filepath, use_preprocessing)

        # Create output files if successful
        if results.get('success'):
            if 'pages' in results:
                # Multi-page PDF
                output_files = []
                for page in results['pages']:
                    if page.get('success'):
                        base_name = f"{os.path.splitext(os.path.basename(filepath))[0]}_page_{page['page_number']}"
                        files = create_output_package(page, base_name, str(file_manager.outputs_dir))
                        output_files.append(files)
                results['output_files'] = output_files
            else:
                # Single image
                base_name = os.path.splitext(os.path.basename(filepath))[0]
                files = create_output_package(results, base_name, str(file_manager.outputs_dir))
                results['output_files'] = files

        # Final safety check before returning
        results = clean_for_json(results)

        return app.response_class(
            response=json.dumps(results, cls=SafeJSONEncoder),
            status=200,
            mimetype='application/json'
        )

    except Exception as e:
        logger.error(f"Error processing document: {e}", exc_info=True)
        error_response = clean_for_json({'error': str(e)})
        return app.response_class(
            response=json.dumps(error_response, cls=SafeJSONEncoder),
            status=500,
            mimetype='application/json'
        )


@app.route('/api/download/<filename>')
def download_file(filename):
    """Download output file"""
    filepath = file_manager.get_output_path(filename)

    if not os.path.exists(filepath):
        return jsonify({'error': 'File not found'}), 404

    return send_file(filepath, as_attachment=True)


@app.route('/api/health')
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'ok',
        'version': 'LLM-ONLY',
        'components': {
            'preprocessor': True,
            'ocr_engine': ocr_engine.initialized if hasattr(ocr_engine, 'initialized') else True,
            'classifier': True,
            'llm_processor': llm_processor.available,
            'llm_model': llm_processor.model_name if llm_processor.available else None
        }
    })


@app.route('/api/document-types')
def get_document_types():
    """Get list of supported document types"""
    from document_types import DOCUMENT_TYPES

    types = []
    for doc_type, info in DOCUMENT_TYPES.items():
        types.append({
            'name': doc_type,
            'fields': info['fields'],
            'keywords': info.get('keywords', [])[:5]  # First 5 keywords
        })

    return jsonify({
        'document_types': types,
        'total': len(types)
    })


# =============================================================================
# MAIN
# =============================================================================

if __name__ == '__main__':
    # Create necessary directories
    os.makedirs('uploads', exist_ok=True)
    os.makedirs('outputs', exist_ok=True)
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static', exist_ok=True)

    # Print startup info
    print("\n" + "=" * 60)
    print("DOCUMENT EXTRACTION SYSTEM - LLM-ONLY VERSION")
    print("=" * 60)
    print(f"OCR Engine: {'Surya' if hasattr(ocr_engine, 'initialized') and ocr_engine.initialized else 'Tesseract'}")
    print(f"LLM Available: {llm_processor.available}")
    if llm_processor.available:
        print(f"LLM Model: {llm_processor.model_name}")
    else:
        print("\nWARNING: LLM (Ollama) is not available!")
        print("To enable field extraction:")
        print("  1. Install Ollama: https://ollama.ai")
        print("  2. Start Ollama: ollama serve")
        print(f"  3. Pull model: ollama pull {llm_processor.model_name}")
    print("=" * 60)
    print("\nPIPELINE:")
    print("  Stage 1: Image Preprocessing")
    print("  Stage 2: OCR (Surya/Tesseract)")
    print("  Stage 3: Classification + LLM Extraction")
    print("  Stage 4: Output (JSON + CSV)")
    print("=" * 60)
    print("\nSupported Document Types: 15")
    print("  - DOB Certificate")
    print("  - Experience Certificate")
    print("  - Age Relaxation")
    print("  - Professional Registration")
    print("  - ST/OBC/SC/EWS Community Certificates")
    print("  - Education Certificate")
    print("  - Name Change Certificate")
    print("  - Photo ID")
    print("  - Writing Extremity")
    print("  - Disability Certificate")
    print("  - Matriculation Certificate")
    print("  - OBC Community (detailed)")
    print("=" * 60)
    print("\nStarting Flask server...")
    print("Access the application at: http://localhost:5000")
    print("=" * 60 + "\n")

    # Run Flask app
    app.run(debug=True, host='0.0.0.0', port=5000)
