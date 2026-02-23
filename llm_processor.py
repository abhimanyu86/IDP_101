"""
LLM Processor - Primary Field Extraction Engine (UPDATED FOR GCP)
Uses local or remote Ollama LLM for all document field extraction.

CHANGES:
- Support for remote Ollama servers (GCP VMs)
- Configurable model selection (1.5b → 14b/32b)
- Better timeout handling for larger models
- Auto-load from .env file
"""

import json
import requests
import logging
import re
import math
import os

# Load configuration from .env
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Try to import from config.py, fallback to environment variables
try:
    from config import LLM_MODEL, OLLAMA_URL, LLM_TIMEOUT
except ImportError:
    LLM_MODEL = os.getenv("LLM_MODEL", "qwen2.5:14b")
    OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
    LLM_TIMEOUT = int(os.getenv("LLM_TIMEOUT", "300"))

from document_types import DOCUMENT_TYPES, get_document_fields
from document_prompts import (
    ENHANCED_DOCUMENT_TYPES,
    generate_document_specific_prompt,
    generate_generic_prompt,
    classify_document_by_keywords,
    get_document_fields as get_enhanced_fields,
    validate_field_names,
    normalize_field_names,
    is_multi_entry_document
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def safe_float(value, default=0.0):
    """Safely convert value to float, handling NaN and inf"""
    try:
        result = float(value)
        if math.isnan(result) or math.isinf(result):
            return default
        return result
    except (ValueError, TypeError):
        return default


class LLMProcessor:
    """
    LLM-based document processor using Ollama.
    This is the PRIMARY and ONLY method for field extraction.
    Supports both local and remote (GCP VM) deployments.
    """

    def __init__(self, model_name=None, ollama_url=None, timeout=None):
        """
        Initialize LLM Processor.

        Args:
            model_name: Ollama model name (default: from .env or "qwen2.5:14b")
            ollama_url: Ollama API endpoint (default: from .env or "http://localhost:11434")
            timeout: Request timeout in seconds (default: from .env or 300)
        """
        self.model_name = model_name or LLM_MODEL
        self.ollama_url = ollama_url or OLLAMA_URL
        self.timeout = timeout or LLM_TIMEOUT
        self.api_endpoint = f"{self.ollama_url}/api/generate"

        # Determine if this is a remote server
        self.is_remote = "localhost" not in self.ollama_url and "127.0.0.1" not in self.ollama_url

        # Check if Ollama is running
        self.available = self._check_ollama()

    def _check_ollama(self):
        """Check if Ollama is running and model is available"""
        try:
            logger.info(f"Connecting to Ollama at: {self.ollama_url}")
            
            response = requests.get(f"{self.ollama_url}/api/tags", timeout=5)
            
            if response.status_code == 200:
                models = response.json().get('models', [])
                model_names = [m['name'] for m in models]

                if self.model_name in model_names:
                    logger.info(f"✓ Connected to Ollama {'(REMOTE)' if self.is_remote else '(LOCAL)'}")
                    logger.info(f"✓ Model available: {self.model_name}")
                    
                    # Show model size info
                    for model in models:
                        if model['name'] == self.model_name:
                            size_gb = model.get('size', 0) / (1024**3)
                            logger.info(f"  Model size: {size_gb:.1f} GB")
                    
                    return True
                else:
                    logger.warning(f"✗ Model {self.model_name} not found")
                    logger.warning(f"  Available models: {model_names}")
                    logger.warning(f"  Install with: ollama pull {self.model_name}")
                    return False
            else:
                logger.warning(f"✗ Ollama responded with status {response.status_code}")
                return False
                
        except requests.exceptions.Timeout:
            logger.error(f"✗ Connection timeout to {self.ollama_url}")
            logger.error("  Check if Ollama is running and firewall allows access")
            return False
            
        except requests.exceptions.ConnectionError as e:
            logger.error(f"✗ Cannot connect to Ollama at {self.ollama_url}")
            if self.is_remote:
                logger.error("  For GCP VM:")
                logger.error("    1. Check VM is running: gcloud compute instances list")
                logger.error("    2. Check firewall: gcloud compute firewall-rules list | grep ollama")
                logger.error("    3. Check Ollama service: sudo systemctl status ollama")
            else:
                logger.error("  For local Ollama:")
                logger.error("    1. Install: https://ollama.ai")
                logger.error("    2. Start: ollama serve")
            return False
            
        except Exception as e:
            logger.error(f"✗ Unexpected error checking Ollama: {e}")
            return False

    def generate_prompt(self, ocr_text, doc_type=None):
        """
        Generate prompt for LLM using document-specific templates.

        Args:
            ocr_text: OCR extracted text
            doc_type: Document type (if known from classification)

        Returns:
            Formatted prompt string optimized for the document type
        """
        # If document type is known, use document-specific prompt
        if doc_type and doc_type in ENHANCED_DOCUMENT_TYPES:
            logger.info(f"Using document-specific prompt for: {doc_type}")
            return generate_document_specific_prompt(doc_type, ocr_text)

        # If document type is unknown, try to classify first
        if not doc_type:
            classified_type, confidence = classify_document_by_keywords(ocr_text)
            if classified_type and confidence > 0.2:
                logger.info(f"Auto-classified as {classified_type} (confidence: {confidence:.2f})")
                return generate_document_specific_prompt(classified_type, ocr_text)

        # Fall back to generic prompt
        logger.info("Using generic prompt (document type unknown)")
        return generate_generic_prompt(ocr_text)

    def call_llm(self, prompt, max_tokens=2000, temperature=0.05):
        """
        Call Ollama LLM API.

        Args:
            prompt: Input prompt
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature (0.0 - 1.0)

        Returns:
            LLM response text or None on error
        """
        if not self.available:
            logger.error("Ollama is not available. Please check connection.")
            return None

        payload = {
            "model": self.model_name,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens
            }
        }

        logger.info(f"Calling LLM: {self.model_name} @ {self.ollama_url}")
        logger.info(f"  Timeout: {self.timeout}s | Temperature: {temperature}")

        try:
            response = requests.post(
                self.api_endpoint,
                json=payload,
                timeout=self.timeout  # Use configurable timeout
            )

            if response.status_code == 200:
                result = response.json()
                response_text = result.get('response', '')
                
                # Log performance metrics
                eval_count = result.get('eval_count', 0)
                eval_duration = result.get('eval_duration', 0) / 1e9  # nanoseconds to seconds
                
                if eval_count > 0 and eval_duration > 0:
                    tokens_per_sec = eval_count / eval_duration
                    logger.info(f"  Generated {eval_count} tokens in {eval_duration:.1f}s ({tokens_per_sec:.1f} tok/s)")
                
                return response_text
            else:
                logger.error(f"LLM API error: {response.status_code} - {response.text}")
                return None

        except requests.exceptions.Timeout:
            logger.error(f"LLM request timed out after {self.timeout} seconds")
            logger.error("  Suggestions:")
            logger.error("    1. Increase timeout in .env")
            logger.error("    2. Use smaller model")
            logger.error("    3. Check VM CPU/RAM usage")
            return None
            
        except requests.exceptions.ConnectionError as e:
            logger.error(f"Cannot connect to Ollama: {e}")
            if self.is_remote:
                logger.error("  Check GCP VM is running and accessible")
            return None
            
        except Exception as e:
            logger.error(f"Error calling LLM: {e}", exc_info=True)
            return None

    def parse_llm_response(self, response_text):
        """
        Parse LLM response and extract JSON.

        Args:
            response_text: Raw LLM response

        Returns:
            dict: Parsed JSON or None
        """
        if not response_text:
            logger.error("Empty LLM response")
            return None

        try:
            # Try direct JSON parse
            return json.loads(response_text)
        except json.JSONDecodeError:
            pass

        # Try to extract JSON from markdown code blocks
        json_pattern = r'```(?:json)?\s*(\{.*?\})\s*```'
        match = re.search(json_pattern, response_text, re.DOTALL)

        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass

        # Try to find any JSON object
        json_pattern = r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}'
        matches = re.findall(json_pattern, response_text, re.DOTALL)

        for match in matches:
            try:
                parsed = json.loads(match)
                # Validate it has required keys
                if 'document_type' in parsed or 'fields' in parsed:
                    return parsed
            except json.JSONDecodeError:
                continue

        logger.error("Could not parse JSON from LLM response")
        logger.debug(f"Raw response: {response_text[:500]}")
        return None

    def process_document(self, ocr_text, doc_type=None):
        """
        Process document using LLM - PRIMARY EXTRACTION METHOD.
        This is the ONLY method for field extraction (no regex fallback).

        Args:
            ocr_text: OCR extracted text
            doc_type: Document type (if known from classification)

        Returns:
            dict: Extraction results with document_type and fields
        """
        if not self.available:
            logger.error("LLM not available - cannot extract fields")
            return {
                'success': False,
                'error': 'LLM not available. Please start Ollama service.',
                'document_type': doc_type,
                'fields': {}
            }

        if not ocr_text or len(ocr_text.strip()) < 5:
            logger.error("Invalid OCR text for LLM processing")
            return {
                'success': False,
                'error': 'Invalid or insufficient OCR text',
                'document_type': doc_type,
                'fields': {}
            }

        # Auto-classify if doc_type is not provided
        if not doc_type:
            classified_type, confidence = classify_document_by_keywords(ocr_text)
            if classified_type and confidence > 0.2:
                doc_type = classified_type
                logger.info(f"Auto-classified document as: {doc_type} (confidence: {confidence:.2f})")

        logger.info(f"Processing document with LLM: {doc_type or 'unknown'}")

        try:
            # Generate document-specific prompt
            prompt = self.generate_prompt(ocr_text, doc_type)

            # Log prompt length for debugging
            logger.debug(f"Generated prompt length: {len(prompt)} characters")

            # Call LLM
            response = self.call_llm(prompt)

            if response is None:
                return {
                    'success': False,
                    'error': 'LLM call failed or timed out',
                    'document_type': doc_type,
                    'fields': {}
                }

            # Parse response
            parsed = self.parse_llm_response(response)

            if parsed is None:
                logger.error("Failed to parse LLM response")
                return {
                    'success': False,
                    'error': 'Failed to parse LLM response',
                    'document_type': doc_type,
                    'fields': {},
                    'raw_llm_response': response[:500]
                }

            # Validate response structure
            if 'fields' not in parsed:
                logger.error("LLM response missing 'fields' key")
                return {
                    'success': False,
                    'error': 'Invalid LLM response structure - missing fields',
                    'document_type': doc_type,
                    'fields': {}
                }

            # Get LLM results
            llm_doc_type = parsed.get('document_type', doc_type)
            llm_fields = parsed.get('fields', {})

            # Get expected field names for validation
            expected_fields = get_enhanced_fields(llm_doc_type) if llm_doc_type else []

            # Validate field names
            is_valid, error_msg = validate_field_names(llm_fields, expected_fields)

            if not is_valid:
                logger.warning(f"Field name validation failed: {error_msg}")
                logger.warning("Attempting to normalize field names...")

                # Try to fix field names
                llm_fields = normalize_field_names(llm_fields, expected_fields)
                logger.info(f"Normalized fields to: {list(llm_fields.keys())}")
            else:
                logger.info("Field names validated successfully")

            # Count non-null fields for confidence
            non_null_count = sum(1 for v in llm_fields.values() if v is not None and v != "" and v != "null")
            total_fields = len(llm_fields) if llm_fields else 1
            field_confidence = non_null_count / total_fields

            logger.info(f"LLM classified as: {llm_doc_type}")
            logger.info(f"LLM extracted {non_null_count}/{total_fields} fields")

            return {
                'success': True,
                'document_type': llm_doc_type,
                'fields': llm_fields,
                'llm_processed': True,
                'field_validation_passed': is_valid,
                'classification_confidence': 0.9,
                'field_extraction_confidence': field_confidence,
                'overall_confidence': 0.9 * field_confidence,
                'is_multi_entry': is_multi_entry_document(llm_doc_type) if llm_doc_type else False
            }

        except Exception as e:
            logger.error(f"Unexpected error in LLM processing: {e}", exc_info=True)
            return {
                'success': False,
                'error': str(e),
                'document_type': doc_type,
                'fields': {}
            }


# =============================================================================
# TESTING
# =============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("LLM PROCESSOR - TESTING")
    print("=" * 60)

    test_text = """
    WEST BENGAL MEDICAL COUNCIL
    Constituated by the Govt. of West Bengal under Bengal Medical Act, 1914
    IB - 196, Sector - III, Salt Lake, Kolkata - 700 106, West Bengal
    Updated Registration Certificate - 2022
    Registration No. 74546 dated 17-05-2016
    Name: MODAK, DR. PARADARSHI
    Father's Name: BISWANATH MODAK
    Sex: MALE
    Address: Permanent NAHABAT, ARGORI PALLISHREE, PO : ARGORI HOWRAH 711302 WEST BENGAL INDIA
    Qualification: Basic M B B S (West Bengal University of Health Sciences), 2016
    Additional: M D ( Gent. Med. ) ( West Bengal University of Health Sciences) , 2022
    Registrar, WBMC
    VALID TILL: 31.12.2026
    """

    print("\n--- Initializing LLM Processor ---")
    print(f"Model: {LLM_MODEL}")
    print(f"URL: {OLLAMA_URL}")
    print(f"Timeout: {LLM_TIMEOUT}s")
    
    processor = LLMProcessor()

    if processor.available:
        print("\n--- Test: Processing Document ---")
        result = processor.process_document(test_text, doc_type="Professional Registration")

        print(f"\nSuccess: {result.get('success')}")
        print(f"Document Type: {result.get('document_type')}")
        print(f"Overall Confidence: {result.get('overall_confidence', 0):.2f}")
        print("\nExtracted Fields:")
        for field, value in result.get('fields', {}).items():
            print(f"  {field}: {value}")
    else:
        print("\n" + "=" * 60)
        print("Ollama is not available")
        print("=" * 60)
        print("\nTo enable LLM processing:")
        print("1. Make sure VM is running: gcloud compute instances list")
        print("2. Check .env file has correct OLLAMA_URL")
        print("3. Test connection: curl http://YOUR_IP:11434/api/tags")
        print("=" * 60)