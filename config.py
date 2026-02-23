"""
Configuration for Document Processing System
Supports both local and remote (GCP VM) Ollama deployments
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# =============================================================================
# LLM CONFIGURATION
# =============================================================================

# Model Selection - Choose your model
# Options:
#   - "qwen2:1.5b"     - Current (too small, low accuracy)
#   - "qwen2.5:7b"     - Decent upgrade, needs ~8GB RAM
#   - "qwen2.5:14b"    - RECOMMENDED - Best balance (needs ~20GB RAM)
#   - "qwen2.5:32b"    - Maximum accuracy (needs ~40GB RAM)
#   - "mixtral:8x7b"   - Alternative, good reasoning
LLM_MODEL = os.getenv("LLM_MODEL", "qwen2.5:14b")

# Ollama Server URL
# Options:
#   - "http://localhost:11434"           - Local Ollama
#   - "http://YOUR_GCP_IP:11434"         - GCP VM with external IP
#   - "http://10.x.x.x:11434"            - GCP VM with internal IP (if running on GCP)
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")

# LLM Parameters
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.05"))  # Lower = more deterministic
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "2000"))      # Max output length
LLM_TIMEOUT = int(os.getenv("LLM_TIMEOUT", "300"))             # 5 minutes default

# =============================================================================
# OCR CONFIGURATION
# =============================================================================

OCR_LANGUAGES = ['en', 'hi']  # English and Hindi
OCR_DPI = 300                  # DPI for PDF to image conversion

# =============================================================================
# REMOTE OCR CONFIGURATION (GPU Acceleration)
# =============================================================================

# OCR Server URL - Set this to use remote GPU-accelerated OCR
# Options:
#   - "" (empty)                      - Use local OCR (CPU) - may cause OOM errors
#   - "http://34.93.22.47:8000"       - Remote OCR server on GCP VM (GPU)
OCR_SERVER_URL = os.getenv("OCR_SERVER_URL", "http://34.93.22.47:8000")
OCR_TIMEOUT = int(os.getenv("OCR_TIMEOUT", "120"))  # 2 minutes for remote OCR
OCR_BATCH_SIZE = int(os.getenv("OCR_BATCH_SIZE", "3"))  # Batch size for batch OCR (T4 GPU = 3 max)

# =============================================================================
# PROCESSING CONFIGURATION
# =============================================================================

# Batch processing
BATCH_PARALLEL_WORKERS = int(os.getenv("BATCH_WORKERS", "1"))  # Parallel processing threads

# File paths
UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", "./uploads")
OUTPUT_FOLDER = os.getenv("OUTPUT_FOLDER", "./outputs")
TEMP_FOLDER = os.getenv("TEMP_FOLDER", "./temp")

# =============================================================================
# DEPLOYMENT PROFILES
# =============================================================================

PROFILES = {
    "local_small": {
        "model": "qwen2:1.5b",
        "url": "http://localhost:11434",
        "timeout": 120,
        "description": "Current setup - fast but low accuracy"
    },
    "local_medium": {
        "model": "qwen2.5:7b",
        "url": "http://localhost:11434",
        "timeout": 180,
        "description": "Local 7B model - good balance for 16GB RAM machines"
    },
    "gcp_recommended": {
        "model": "qwen2.5:14b",
        "url": "http://YOUR_GCP_IP:11434",  # Replace with actual IP
        "timeout": 300,
        "description": "GCP VM with 14B model - RECOMMENDED"
    },
    "gcp_maximum": {
        "model": "qwen2.5:32b",
        "url": "http://YOUR_GCP_IP:11434",  # Replace with actual IP
        "timeout": 600,
        "description": "GCP VM with 32B model - highest accuracy"
    }
}

def load_profile(profile_name):
    """
    Load a predefined profile
    
    Args:
        profile_name: One of "local_small", "local_medium", "gcp_recommended", "gcp_maximum"
    
    Returns:
        dict with configuration
    """
    if profile_name not in PROFILES:
        raise ValueError(f"Unknown profile: {profile_name}. Available: {list(PROFILES.keys())}")
    
    return PROFILES[profile_name]

def get_current_config():
    """Get current active configuration"""
    return {
        "model": LLM_MODEL,
        "url": OLLAMA_URL,
        "temperature": LLM_TEMPERATURE,
        "max_tokens": LLM_MAX_TOKENS,
        "timeout": LLM_TIMEOUT,
        "ocr_languages": OCR_LANGUAGES,
        "batch_workers": BATCH_PARALLEL_WORKERS
    }

def print_config():
    """Print current configuration"""
    config = get_current_config()
    print("=" * 60)
    print("CURRENT CONFIGURATION")
    print("=" * 60)
    print(f"LLM Model: {config['model']}")
    print(f"Ollama URL: {config['url']}")
    print(f"Temperature: {config['temperature']}")
    print(f"Max Tokens: {config['max_tokens']}")
    print(f"Timeout: {config['timeout']}s")
    print(f"OCR Languages: {config['ocr_languages']}")
    print(f"Batch Workers: {config['batch_workers']}")
    print("=" * 60)

# =============================================================================
# VALIDATION
# =============================================================================

def validate_config():
    """Validate configuration and provide warnings"""
    warnings = []
    
    # Check if using small model
    if "1.5b" in LLM_MODEL.lower():
        warnings.append("⚠️  Using 1.5B model - accuracy may be low. Consider upgrading to 14B.")
    
    # Check if URL is localhost but model is large
    if "localhost" in OLLAMA_URL and any(size in LLM_MODEL.lower() for size in ["14b", "32b"]):
        warnings.append("⚠️  Large model configured for localhost - ensure you have enough RAM!")
    
    # Check timeout
    if "32b" in LLM_MODEL.lower() and LLM_TIMEOUT < 600:
        warnings.append("⚠️  32B model may need timeout > 600s")
    
    return warnings

# =============================================================================
# EXAMPLE .env FILE
# =============================================================================

EXAMPLE_ENV = """
# LLM Configuration
LLM_MODEL=qwen2.5:14b
OLLAMA_URL=http://YOUR_GCP_VM_IP:11434
LLM_TEMPERATURE=0.05
LLM_MAX_TOKENS=2000
LLM_TIMEOUT=300

# Batch Processing
BATCH_WORKERS=2

# File Paths
UPLOAD_FOLDER=./uploads
OUTPUT_FOLDER=./outputs
TEMP_FOLDER=./temp
"""

if __name__ == "__main__":
    print_config()
    
    warnings = validate_config()
    if warnings:
        print("\nConfiguration Warnings:")
        for warning in warnings:
            print(warning)
    
    print("\n" + "=" * 60)
    print("AVAILABLE PROFILES")
    print("=" * 60)
    for name, profile in PROFILES.items():
        print(f"\n{name}:")
        print(f"  Model: {profile['model']}")
        print(f"  URL: {profile['url']}")
        print(f"  Description: {profile['description']}")
    
    print("\n" + "=" * 60)
    print("To use a profile, create a .env file:")
    print("=" * 60)
    print(EXAMPLE_ENV)