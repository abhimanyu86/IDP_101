"""
Test Remote OCR Connection
==========================
Run this script to verify that the remote OCR service is working.

Usage:
    python test_remote_ocr.py
    python test_remote_ocr.py path/to/image.png
"""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import OCR_SERVER_URL, OCR_TIMEOUT


def test_health():
    """Test the health endpoint"""
    import requests

    print("=" * 60)
    print("Testing Remote OCR Service")
    print("=" * 60)
    print(f"OCR Server URL: {OCR_SERVER_URL}")
    print()

    if not OCR_SERVER_URL:
        print("ERROR: OCR_SERVER_URL is not set in config.py or .env")
        return False

    try:
        print("1. Testing health endpoint...")
        response = requests.get(f"{OCR_SERVER_URL}/api/health", timeout=10)

        if response.status_code == 200:
            health = response.json()
            print(f"   Status: {health.get('status', 'unknown')}")
            print(f"   GPU Available: {health.get('gpu', False)}")
            print(f"   GPU Name: {health.get('gpu_name', 'N/A')}")
            print("   ✓ Health check passed!")
            return True
        else:
            print(f"   ✗ Health check failed with status {response.status_code}")
            return False

    except requests.exceptions.ConnectionError:
        print(f"   ✗ Cannot connect to {OCR_SERVER_URL}")
        print("   Make sure the OCR service is running on the VM")
        return False
    except Exception as e:
        print(f"   ✗ Error: {e}")
        return False


def test_ocr_with_image(image_path):
    """Test OCR with an actual image"""
    import requests
    import base64
    from PIL import Image
    import io

    print()
    print(f"2. Testing OCR with image: {image_path}")

    if not os.path.exists(image_path):
        print(f"   ✗ Image not found: {image_path}")
        return False

    try:
        # Load and encode image
        image = Image.open(image_path).convert('RGB')
        print(f"   Image size: {image.size[0]}x{image.size[1]} pixels")

        buffer = io.BytesIO()
        image.save(buffer, format='PNG')
        image_b64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        image_size_mb = len(buffer.getvalue()) / (1024 * 1024)
        print(f"   Encoded size: {image_size_mb:.2f} MB")

        # Send to OCR service
        print(f"   Sending to OCR server (timeout: {OCR_TIMEOUT}s)...")

        response = requests.post(
            f"{OCR_SERVER_URL}/api/ocr",
            json={'image': image_b64, 'languages': ['en', 'hi']},
            timeout=OCR_TIMEOUT
        )

        if response.status_code == 200:
            result = response.json()
            text = result.get('text', '')
            num_lines = len(result.get('lines', []))
            confidence = result.get('confidence', 0)
            proc_time = result.get('processing_time_ms', 0)

            print(f"   ✓ OCR completed in {proc_time}ms")
            print(f"   Lines extracted: {num_lines}")
            print(f"   Confidence: {confidence:.2f}")
            print()
            print("   === Extracted Text (first 500 chars) ===")
            print(f"   {text[:500]}...")
            return True
        else:
            error = response.json().get('error', 'Unknown error')
            print(f"   ✗ OCR failed: {error}")
            return False

    except requests.exceptions.Timeout:
        print(f"   ✗ Request timed out after {OCR_TIMEOUT}s")
        return False
    except Exception as e:
        print(f"   ✗ Error: {e}")
        return False


def test_ocr_engine():
    """Test through the OCR engine module"""
    print()
    print("3. Testing through ocr_engine module...")

    try:
        from ocr_engine import get_ocr_engine

        engine = get_ocr_engine()
        engine_type = type(engine).__name__

        print(f"   Engine type: {engine_type}")
        print(f"   Initialized: {engine.initialized}")

        if engine_type == "RemoteOCREngine":
            print("   ✓ Remote OCR engine loaded successfully!")
            return True
        else:
            print(f"   ⚠ Warning: Using {engine_type} instead of RemoteOCREngine")
            print("   Check OCR_SERVER_URL in config.py")
            return False

    except Exception as e:
        print(f"   ✗ Error: {e}")
        return False


def main():
    # Test health
    health_ok = test_health()

    if not health_ok:
        print()
        print("=" * 60)
        print("FAILED: Cannot connect to remote OCR service")
        print("=" * 60)
        print()
        print("Checklist:")
        print("  1. Is the OCR service running on the VM?")
        print("     SSH to VM and run: python ocr_service.py")
        print()
        print("  2. Is port 8000 open in GCP firewall?")
        print("     Run: gcloud compute firewall-rules list | grep 8000")
        print()
        print("  3. Is OCR_SERVER_URL correct in .env?")
        print(f"     Current: {OCR_SERVER_URL}")
        return

    # Test OCR engine module
    test_ocr_engine()

    # Test with image if provided
    if len(sys.argv) > 1:
        image_path = sys.argv[1]
        test_ocr_with_image(image_path)
    else:
        print()
        print("Tip: Run with an image path to test actual OCR:")
        print("  python test_remote_ocr.py path/to/image.png")

    print()
    print("=" * 60)
    print("SUCCESS: Remote OCR service is working!")
    print("=" * 60)


if __name__ == "__main__":
    main()
