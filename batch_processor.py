"""
Batch Excel Processor - Main Processing Engine
FIXED VERSION with enhanced error handling and debug logging

Reads Excel files, processes listed PDFs, fills empty cells with LLM-extracted data.

CRITICAL APPROACH:
1. Excel ALREADY has registrationid and file_name filled
2. Process ONLY the PDFs listed in file_name column
3. FILL EMPTY CELLS in existing rows (don't add new rows unless multi-page)
4. Multi-page PDFs: Process ALL pages but merge into FIRST page data (Option A)
5. Name Change: Use "New Name" from Excel as context for LLM extraction
"""

import os
import sys
import logging
from datetime import datetime
import openpyxl
from pathlib import Path

# Import existing modules from your project
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from preprocessing import ImagePreprocessor
from ocr_engine import get_ocr_engine
from llm_processor import LLMProcessor
from utils import pdf_to_images, is_pdf, is_image
from document_types import (
    FOLDER_TO_DOCTYPE, FOLDER_TO_EXCEL,
    get_document_fields, get_doctype_from_folder, get_excel_filename
)
from document_prompts import generate_document_specific_prompt
from field_mapper import FieldMapper
from config import OCR_BATCH_SIZE

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ExcelBatchProcessor:
    """
    Main batch processor for Excel-based document extraction.
    
    Process flow:
    1. Load Excel file
    2. Read rows with file_name populated
    3. For each file:
       - Find PDF in folder
       - Convert to images (all pages)
       - OCR each page
       - LLM extraction (merge all pages into single result)
       - Fill empty cells in Excel row
    4. Save updated Excel
    """
    
    def __init__(self, folder_path):
        """
        Initialize batch processor.
        
        Args:
            folder_path: Path to folder containing PDFs and Excel file
                        Example: "D:/IDP_101/data/professional_registration"
        """
        self.folder_path = Path(folder_path)
        
        if not self.folder_path.exists():
            raise ValueError(f"Folder not found: {folder_path}")
        
        # Auto-detect document type and Excel file from folder name
        self.folder_name = self.folder_path.name
        self.doc_type = get_doctype_from_folder(self.folder_name)
        self.excel_filename = get_excel_filename(self.folder_name)

        # Fallback: try parent/child composite key (e.g. "Community_certificate/EWS")
        if not self.doc_type:
            composite_key = f"{self.folder_path.parent.name}/{self.folder_name}"
            self.doc_type = get_doctype_from_folder(composite_key)
            self.excel_filename = get_excel_filename(composite_key)
            if self.doc_type:
                self.folder_name = composite_key

        if not self.doc_type:
            raise ValueError(f"Unknown folder name: {self.folder_name}. "
                           f"Cannot map to document type.")
        
        if not self.excel_filename:
            raise ValueError(f"No Excel file mapping for folder: {self.folder_name}")
        
        self.excel_path = self.folder_path / self.excel_filename
        
        if not self.excel_path.exists():
            raise ValueError(f"Excel file not found: {self.excel_path}")
        
        # Initialize processing components
        self.preprocessor = ImagePreprocessor()
        self.ocr_engine = get_ocr_engine(prefer_surya=True)
        self.llm_processor = LLMProcessor()
        self.field_mapper = FieldMapper()
        
        # Get expected fields for this document type
        self.expected_fields = get_document_fields(self.doc_type)
        
        logger.info(f"Initialized ExcelBatchProcessor:")
        logger.info(f"  Folder: {self.folder_path}")
        logger.info(f"  Document Type: {self.doc_type}")
        logger.info(f"  Excel File: {self.excel_filename}")
        logger.info(f"  Expected Fields: {self.expected_fields}")
    
    def load_excel(self):
        """
        Load Excel file using openpyxl.
        
        Returns:
            (workbook, worksheet, headers)
        """
        logger.info(f"Loading Excel: {self.excel_path}")
        wb = openpyxl.load_workbook(self.excel_path)
        ws = wb.active
        
        # Extract headers from first row
        headers = []
        for cell in ws[1]:
            headers.append(cell.value)
        
        logger.info(f"Excel loaded. Columns: {headers}")
        return wb, ws, headers
    
    def get_rows_to_process(self, worksheet, headers):
        """
        Get list of rows that have file_name populated.
        
        Args:
            worksheet: openpyxl worksheet
            headers: List of column names
        
        Returns:
            List of (row_idx, registration_id, file_name, existing_data)
        """
        # Find column indices
        reg_id_col = None
        file_name_col = None
        
        for idx, header in enumerate(headers):
            header_lower = header.lower() if header else ""
            if 'registration' in header_lower and 'id' in header_lower:
                reg_id_col = idx
            elif 'file' in header_lower and 'name' in header_lower:
                file_name_col = idx
        
        if file_name_col is None:
            raise ValueError("Cannot find 'file_name' column in Excel")
        
        rows_to_process = []
        
        # Iterate through data rows (skip header)
        for row_idx, row in enumerate(worksheet.iter_rows(min_row=2), start=2):
            file_name = row[file_name_col].value if file_name_col < len(row) else None
            
            if not file_name:
                continue  # Skip rows without file_name
            
            registration_id = row[reg_id_col].value if reg_id_col is not None else None
            
            # Extract existing data from this row
            existing_data = {}
            for col_idx, cell in enumerate(row):
                if col_idx < len(headers):
                    existing_data[headers[col_idx]] = cell.value
            
            rows_to_process.append((row_idx, registration_id, file_name, existing_data))
        
        logger.info(f"Found {len(rows_to_process)} rows to process")
        return rows_to_process
    
    def process_pdf_multipage_merged(self, pdf_path, context=None):
        """
        Process a PDF (all pages) and merge results into single extraction.

        OPTIMIZED: Uses batch OCR for multi-page PDFs (up to OCR_BATCH_SIZE at once)

        Args:
            pdf_path: Path to PDF file
            context: Additional context for extraction (e.g., {"new_name": "..."} for Name Change)

        Returns:
            Dictionary of extracted fields
        """
        logger.info(f"Processing PDF: {pdf_path.name}")

        # Convert PDF to images
        try:
            images = pdf_to_images(str(pdf_path), output_dir=None)
            logger.info(f"  Converted to {len(images)} page(s)")
        except Exception as e:
            logger.error(f"  Failed to convert PDF: {e}")
            return {}

        if not images:
            logger.warning(f"  No pages in PDF")
            return {}

        # ============================================================
        # BATCH OCR: Process multiple pages at once if supported
        # ============================================================
        ocr_texts = []

        if hasattr(self.ocr_engine, 'supports_batch') and self.ocr_engine.supports_batch():
            # Use batch OCR for efficiency
            logger.info(f"  Using BATCH OCR (batch_size={OCR_BATCH_SIZE})")

            # Process images in batches
            for batch_start in range(0, len(images), OCR_BATCH_SIZE):
                batch_end = min(batch_start + OCR_BATCH_SIZE, len(images))
                batch_images = images[batch_start:batch_end]

                logger.info(f"  OCR Batch: pages {batch_start+1}-{batch_end} of {len(images)}")

                try:
                    batch_results = self.ocr_engine.extract_text_batch(batch_images)

                    for idx, result in enumerate(batch_results):
                        page_num = batch_start + idx + 1
                        ocr_text = result.get('text', '')

                        if ocr_text and len(ocr_text.strip()) >= 10:
                            ocr_texts.append((page_num, ocr_text))
                            logger.info(f"    Page {page_num}: {len(ocr_text)} chars extracted")
                        else:
                            logger.warning(f"    Page {page_num}: Insufficient OCR text")

                except Exception as e:
                    logger.error(f"  Batch OCR failed: {e}, falling back to sequential")
                    # Fallback to sequential for this batch
                    for idx, image in enumerate(batch_images):
                        page_num = batch_start + idx + 1
                        try:
                            result = self.ocr_engine.extract_text(image)
                            ocr_text = result.get('text', '')
                            if ocr_text and len(ocr_text.strip()) >= 10:
                                ocr_texts.append((page_num, ocr_text))
                        except Exception as e2:
                            logger.error(f"    Page {page_num}: OCR error - {e2}")
        else:
            # Sequential OCR (fallback or local OCR)
            logger.info(f"  Using SEQUENTIAL OCR")
            for page_num, image in enumerate(images, start=1):
                try:
                    result = self.ocr_engine.extract_text(image)
                    ocr_text = result.get('text', '')

                    if ocr_text and len(ocr_text.strip()) >= 10:
                        ocr_texts.append((page_num, ocr_text))
                        logger.info(f"    Page {page_num}: {len(ocr_text)} chars extracted")
                    else:
                        logger.warning(f"    Page {page_num}: Insufficient OCR text")

                except Exception as e:
                    logger.error(f"    Page {page_num}: OCR error - {e}")

        if not ocr_texts:
            logger.warning(f"  No OCR text extracted from any page")
            return {}

        logger.info(f"  OCR completed: {len(ocr_texts)} pages with text")

        # ============================================================
        # LLM EXTRACTION: Process each page's text (sequential)
        # ============================================================
        all_pages_data = []

        for page_num, ocr_text in ocr_texts:
            logger.info(f"  LLM Processing page {page_num}")

            try:
                # LLM Extraction
                prompt = generate_document_specific_prompt(self.doc_type, ocr_text, context)
                llm_response = self.llm_processor.call_llm(prompt)

                if not llm_response:
                    logger.warning(f"    Page {page_num}: LLM call failed")
                    continue

                logger.info(f"    LLM response: {len(llm_response)} chars")

                # Parse response
                extracted = self.llm_processor.parse_llm_response(llm_response)

                # Try alternative parsing if needed
                if not extracted:
                    logger.warning(f"    Page {page_num}: Failed to parse, trying alternative...")
                    try:
                        import json
                        import re
                        json_matches = re.findall(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', llm_response, re.DOTALL)

                        for json_str in json_matches:
                            try:
                                test_parse = json.loads(json_str)
                                if isinstance(test_parse, dict) and len(test_parse) > 0:
                                    extracted = test_parse
                                    logger.info(f"    ✓ Alternative parsing succeeded!")
                                    break
                            except:
                                continue
                    except Exception as e:
                        logger.debug(f"    Alternative parsing failed: {e}")

                if extracted:
                    # Unwrap "fields" key if present
                    if "fields" in extracted and isinstance(extracted["fields"], dict):
                        extracted = extracted["fields"]

                    # Remove "document_type" key if present
                    if "document_type" in extracted:
                        del extracted["document_type"]

                    logger.info(f"    Extracted {len(extracted)} fields")
                    all_pages_data.append(extracted)
                else:
                    logger.warning(f"    Page {page_num}: No data extracted")

            except Exception as e:
                logger.error(f"    Page {page_num}: LLM error - {e}")
                continue

        # ============================================================
        # MERGE: Combine data from all pages
        # ============================================================
        if not all_pages_data:
            logger.warning(f"  No data extracted from {pdf_path.name}")
            return {}

        # Strategy: Use first non-null value for each field across all pages
        merged_data = {}
        for page_data in all_pages_data:
            for field, value in page_data.items():
                if value and value != "null" and field not in merged_data:
                    merged_data[field] = value

        logger.info(f"  ✓ Merged data from {len(all_pages_data)} pages: {len(merged_data)} fields")
        if merged_data:
            logger.info(f"  📦 Final merged fields:")
            for field_name, field_value in merged_data.items():
                value_preview = str(field_value)[:50]
                logger.info(f"     • {field_name}: {value_preview}")
        else:
            logger.warning(f"  ⚠️  All extracted fields were null/empty!")

        return merged_data

    def process_image_file(self, image_path, context=None):
        """
        Process a single image file (JPG, PNG, etc.)

        Args:
            image_path: Path to image file
            context: Additional context for extraction

        Returns:
            Dictionary of extracted fields
        """
        from PIL import Image

        logger.info(f"Processing Image: {image_path.name}")

        # Load image
        try:
            image = Image.open(str(image_path))
            # Convert to RGB if necessary (handles PNG with alpha, etc.)
            if image.mode != 'RGB':
                image = image.convert('RGB')
            logger.info(f"  Loaded image: {image.size[0]}x{image.size[1]}")
        except Exception as e:
            logger.error(f"  Failed to load image: {e}")
            return {}

        # OCR the image
        try:
            result = self.ocr_engine.extract_text(image)
            ocr_text = result.get('text', '')

            if not ocr_text or len(ocr_text.strip()) < 10:
                logger.warning(f"  Insufficient OCR text extracted")
                return {}

            logger.info(f"  OCR extracted: {len(ocr_text)} chars")
        except Exception as e:
            logger.error(f"  OCR error: {e}")
            return {}

        # LLM Extraction
        try:
            prompt = generate_document_specific_prompt(self.doc_type, ocr_text, context)
            llm_response = self.llm_processor.call_llm(prompt)

            if not llm_response:
                logger.warning(f"  LLM call failed")
                return {}

            logger.info(f"  LLM response: {len(llm_response)} chars")

            # Parse response
            extracted = self.llm_processor.parse_llm_response(llm_response)

            # Try alternative parsing if needed
            if not extracted:
                logger.warning(f"  Failed to parse, trying alternative...")
                try:
                    import json
                    import re
                    json_matches = re.findall(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', llm_response, re.DOTALL)

                    for json_str in json_matches:
                        try:
                            test_parse = json.loads(json_str)
                            if isinstance(test_parse, dict) and len(test_parse) > 0:
                                extracted = test_parse
                                logger.info(f"  ✓ Alternative parsing succeeded!")
                                break
                        except:
                            continue
                except Exception as e:
                    logger.debug(f"  Alternative parsing failed: {e}")

            if extracted:
                # Unwrap "fields" key if present
                if "fields" in extracted and isinstance(extracted["fields"], dict):
                    extracted = extracted["fields"]

                # Remove "document_type" key if present
                if "document_type" in extracted:
                    del extracted["document_type"]

                logger.info(f"  ✓ Extracted {len(extracted)} fields")
                if extracted:
                    logger.info(f"  📦 Extracted fields:")
                    for field_name, field_value in extracted.items():
                        value_preview = str(field_value)[:50]
                        logger.info(f"     • {field_name}: {value_preview}")

                return extracted
            else:
                logger.warning(f"  No data extracted")
                return {}

        except Exception as e:
            logger.error(f"  LLM error: {e}")
            return {}

    def process_single_row(self, row_idx, registration_id, file_name, existing_data, worksheet, headers):
        """
        Process a single Excel row - find PDF, extract data, fill cells.
        
        Args:
            row_idx: Excel row index (1-based)
            registration_id: Registration ID from Excel
            file_name: File name from Excel
            existing_data: Dictionary of existing row data
            worksheet: openpyxl worksheet
            headers: List of column names
        
        Returns:
            bool: Success status
        """
        # Ensure file_name is a string (Excel may read numbers as int/float)
        file_name = str(file_name).strip()

        logger.info(f"\n{'='*80}")
        logger.info(f"Processing Row {row_idx}: {file_name}")
        logger.info(f"{'='*80}")

        # Find file (PDF or image)
        file_path = self.folder_path / file_name
        is_image_file = False

        # Try exact file name first
        if not file_path.exists():
            # Try with .pdf extension
            pdf_path = self.folder_path / f"{file_name}.pdf"
            if pdf_path.exists():
                file_path = pdf_path
            else:
                # Try common image extensions
                image_extensions = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif']
                found = False
                for ext in image_extensions:
                    img_path = self.folder_path / f"{file_name}{ext}"
                    if img_path.exists():
                        file_path = img_path
                        is_image_file = True
                        found = True
                        logger.info(f"  Found image file: {file_path.name}")
                        break

                if not found:
                    logger.error(f"  File not found: {file_name} (tried .pdf and image extensions)")
                    return False
        else:
            # Check if the exact file is an image
            is_image_file = is_image(str(file_path))
        
        # Prepare context for Name Change
        context = None
        if self.doc_type == "Name Change Certificate":
            # Get "New Name" from existing data
            new_name_col = None
            for col_name in headers:
                if "new name" in col_name.lower():
                    new_name_col = col_name
                    break

            if new_name_col and existing_data.get(new_name_col):
                new_name = existing_data[new_name_col]
                context = {"new_name": new_name}
                logger.info(f"  Name Change Context: New Name = {new_name}")

        # Process file (PDF or image)
        if is_image_file:
            extracted_data = self.process_image_file(file_path, context)
        else:
            extracted_data = self.process_pdf_multipage_merged(file_path, context)
        
        if not extracted_data:
            logger.warning(f"  ⚠️  No data extracted from {file_name}")
            return False
        
        # Map to Excel format
        mapped_data = self.field_mapper.map_to_excel_row(extracted_data, headers, self.doc_type)
        
        # Merge with existing row (overwrite existing values with new extractions)
        final_data = self.field_mapper.merge_with_existing_row(
            existing_data, mapped_data, headers, overwrite=True
        )
        
        # Write to Excel cells
        for col_idx, col_name in enumerate(headers):
            if col_name in final_data:
                cell_value = final_data[col_name]
                worksheet.cell(row_idx, col_idx + 1).value = cell_value
        
        logger.info(f"  ✓ Row {row_idx} updated successfully")
        return True
    
    def run(self):
        """
        Main execution method - process all rows in Excel.
        
        Returns:
            Dictionary with processing statistics
        """
        start_time = datetime.now()
        
        print("\n" + "=" * 80)
        print("EXCEL BATCH PROCESSOR - Starting")
        print("=" * 80)
        print(f"Folder: {self.folder_path}")
        print(f"Document Type: {self.doc_type}")
        print(f"Excel File: {self.excel_filename}")
        print("=" * 80)
        
        # Check if LLM is available
        if not self.llm_processor.available:
            print("\n❌ ERROR: Ollama LLM is not available!")
            print("Please start Ollama service: ollama serve")
            print(f"And pull model: ollama pull {self.llm_processor.model_name}")
            return {
                'success': False,
                'error': 'LLM not available'
            }
        
        # Load Excel
        try:
            wb, ws, headers = self.load_excel()
        except Exception as e:
            logger.error(f"Failed to load Excel: {e}")
            return {
                'success': False,
                'error': str(e)
            }
        
        # Get rows to process
        rows_to_process = self.get_rows_to_process(ws, headers)
        
        if not rows_to_process:
            print("\n⚠️  No rows to process (no file_name entries found)")
            return {
                'success': True,
                'rows_processed': 0,
                'message': 'No rows with file_name found'
            }
        
        print(f"\nFound {len(rows_to_process)} rows to process\n")
        print("=" * 80)
        print("Processing PDFs...")
        print("=" * 80)
        
        # Process each row
        success_count = 0
        failed_count = 0
        
        for idx, (row_idx, reg_id, file_name, existing_data) in enumerate(rows_to_process, start=1):
            print(f"\n[{idx}/{len(rows_to_process)}] Row {row_idx}: {file_name}")
            
            try:
                success = self.process_single_row(row_idx, reg_id, file_name, existing_data, ws, headers)
                if success:
                    success_count += 1
                else:
                    failed_count += 1
            except Exception as e:
                logger.error(f"  Error processing row {row_idx}: {e}", exc_info=True)
                failed_count += 1
        
        # Save Excel
        print("\n" + "=" * 80)
        print("Saving Excel file...")
        try:
            wb.save(str(self.excel_path))
            print(f"✓ Excel saved: {self.excel_path}")
        except Exception as e:
            logger.error(f"Failed to save Excel: {e}")
            return {
                'success': False,
                'error': f'Failed to save Excel: {e}'
            }
        
        # Summary
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        print("\n" + "=" * 80)
        print("BATCH PROCESSING COMPLETE!")
        print("=" * 80)
        print(f"Total rows processed: {len(rows_to_process)}")
        print(f"Successful: {success_count}")
        print(f"Failed: {failed_count}")
        print(f"Duration: {duration:.1f} seconds ({duration/60:.1f} minutes)")
        print(f"Excel file: {self.excel_path}")
        print("=" * 80)
        
        return {
            'success': True,
            'total_rows': len(rows_to_process),
            'successful': success_count,
            'failed': failed_count,
            'duration_seconds': duration,
            'excel_path': str(self.excel_path)
        }


# =============================================================================
# MAIN - For direct execution
# =============================================================================

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python batch_processor.py <folder_path>")
        print("Example: python batch_processor.py D:/IDP_101/data/professional_registration")
        sys.exit(1)
    
    folder_path = sys.argv[1]
    
    try:
        processor = ExcelBatchProcessor(folder_path)
        results = processor.run()
        
        if results['success']:
            sys.exit(0)
        else:
            sys.exit(1)
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)