"""
Utility Functions
PDF handling, format conversion, file management
"""

import os
import json
import csv
import logging
from pathlib import Path
import fitz  # PyMuPDF
from PIL import Image

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def pdf_to_images(pdf_path, output_dir=None, dpi=300):
    """
    Convert PDF pages to images
    
    Args:
        pdf_path: Path to PDF file
        output_dir: Directory to save images (if None, returns images as arrays)
        dpi: DPI for conversion (higher = better quality but larger file)
    
    Returns:
        List of image paths or PIL Image objects
    """
    logger.info(f"Converting PDF to images: {pdf_path}")
    
    try:
        doc = fitz.open(pdf_path)
        images = []
        
        for page_num in range(len(doc)):
            page = doc[page_num]
            
            # Render page to pixmap
            zoom = dpi / 72  # 72 DPI is default
            mat = fitz.Matrix(zoom, zoom)
            pix = page.get_pixmap(matrix=mat)
            
            # Convert to PIL Image
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            
            if output_dir:
                # Save to file
                os.makedirs(output_dir, exist_ok=True)
                img_path = os.path.join(output_dir, f"page_{page_num + 1}.jpg")
                img.save(img_path, "JPEG", quality=95)
                images.append(img_path)
                logger.info(f"Saved page {page_num + 1} to {img_path}")
            else:
                # Return PIL Image
                images.append(img)
        
        doc.close()
        logger.info(f"Converted {len(images)} pages")
        return images
    
    except Exception as e:
        logger.error(f"Error converting PDF: {e}")
        raise


def is_pdf(file_path):
    """Check if file is a PDF"""
    return file_path.lower().endswith('.pdf')


def is_image(file_path):
    """Check if file is an image"""
    image_extensions = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif']
    return any(file_path.lower().endswith(ext) for ext in image_extensions)


def save_json(data, output_path):
    """Save data as JSON file"""
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    logger.info(f"Saved JSON to {output_path}")


def load_json(input_path):
    """Load JSON file"""
    with open(input_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def json_to_csv(json_data, output_path):
    """
    Convert extraction JSON to CSV
    
    Args:
        json_data: dict with 'document_type' and 'fields'
        output_path: Path to save CSV
    """
    if 'fields' not in json_data:
        logger.error("Invalid JSON data for CSV conversion")
        return False
    
    fields = json_data['fields']
    
    # Write CSV
    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        
        # Write header
        writer.writerow(fields.keys())
        
        # Write values
        writer.writerow(fields.values())
    
    logger.info(f"Saved CSV to {output_path}")
    return True


def create_output_package(extraction_result, base_filename, output_dir):
    """
    Create complete output package (JSON + CSV)
    
    Args:
        extraction_result: Extraction result dict
        base_filename: Base name for output files
        output_dir: Directory to save files
    
    Returns:
        dict with paths to created files
    """
    os.makedirs(output_dir, exist_ok=True)
    
    # Save JSON
    json_path = os.path.join(output_dir, f"{base_filename}.json")
    save_json(extraction_result, json_path)
    
    # Save CSV
    csv_path = os.path.join(output_dir, f"{base_filename}.csv")
    json_to_csv(extraction_result, csv_path)
    
    return {
        'json': json_path,
        'csv': csv_path
    }


def clean_filename(filename):
    """Clean filename for safe file system usage"""
    # Remove or replace unsafe characters
    unsafe_chars = ['<', '>', ':', '"', '/', '\\', '|', '?', '*']
    for char in unsafe_chars:
        filename = filename.replace(char, '_')
    return filename


def get_file_extension(filename):
    """Get file extension"""
    return Path(filename).suffix.lower()


def ensure_directory(directory):
    """Ensure directory exists"""
    os.makedirs(directory, exist_ok=True)
    return directory


def cleanup_temp_files(file_paths):
    """Delete temporary files"""
    for path in file_paths:
        try:
            if os.path.exists(path):
                os.remove(path)
                logger.debug(f"Deleted temp file: {path}")
        except Exception as e:
            logger.warning(f"Could not delete {path}: {e}")


def format_extraction_result(result):
    """
    Format extraction result for display
    
    Args:
        result: Extraction result dict
    
    Returns:
        Formatted string
    """
    output = []
    output.append("=" * 50)
    output.append("DOCUMENT EXTRACTION RESULTS")
    output.append("=" * 50)
    output.append(f"\nDocument Type: {result.get('document_type', 'Unknown')}")
    
    if 'classification_confidence' in result:
        output.append(f"Classification Confidence: {result['classification_confidence']:.2%}")
    
    if 'overall_confidence' in result:
        output.append(f"Overall Confidence: {result['overall_confidence']:.2%}")
    
    if result.get('llm_processed'):
        output.append("✓ Processed by LLM")
    
    output.append("\nExtracted Fields:")
    output.append("-" * 50)
    
    fields = result.get('fields', {})
    for field_name, value in fields.items():
        display_value = value if value is not None else "(not found)"
        output.append(f"{field_name:30} : {display_value}")
    
    output.append("=" * 50)
    
    return "\n".join(output)


class FileManager:
    """Manage file operations for the application"""
    
    def __init__(self, base_dir):
        self.base_dir = Path(base_dir)
        self.uploads_dir = self.base_dir / "uploads"
        self.outputs_dir = self.base_dir / "outputs"
        self.temp_dir = self.base_dir / "temp"
        
        # Create directories
        for directory in [self.uploads_dir, self.outputs_dir, self.temp_dir]:
            directory.mkdir(parents=True, exist_ok=True)
    
    def save_upload(self, file, filename=None):
        """Save uploaded file"""
        if filename is None:
            filename = file.filename
        
        filename = clean_filename(filename)
        filepath = self.uploads_dir / filename
        
        file.save(str(filepath))
        logger.info(f"Saved upload: {filepath}")
        return str(filepath)
    
    def get_temp_path(self, filename):
        """Get path for temporary file"""
        return str(self.temp_dir / clean_filename(filename))
    
    def get_output_path(self, filename):
        """Get path for output file"""
        return str(self.outputs_dir / clean_filename(filename))
    
    def cleanup_temp(self):
        """Clean up temporary directory"""
        import shutil
        if self.temp_dir.exists():
            shutil.rmtree(self.temp_dir)
            self.temp_dir.mkdir()
            logger.info("Cleaned up temp directory")


if __name__ == "__main__":
    # Test utilities
    print("Testing utility functions...")
    
    # Test filename cleaning
    dirty_name = "test<file>name:?.pdf"
    clean_name = clean_filename(dirty_name)
    print(f"Cleaned filename: {dirty_name} -> {clean_name}")
    
    # Test file manager
    fm = FileManager(".")
    print(f"Uploads dir: {fm.uploads_dir}")
    print(f"Outputs dir: {fm.outputs_dir}")
    print(f"Temp dir: {fm.temp_dir}")