"""
Minimal Image Preprocessing for Deep Learning OCR (Surya OCR)

Philosophy:
- Do NOT binarize
- Do NOT sharpen
- Do NOT remove borders
- Do NOT over-process
- Just make text clean and readable
"""

import cv2
import numpy as np
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ImagePreprocessor:
    def __init__(self):
        pass

    def preprocess(self, image_path):
        """
        Minimal preprocessing pipeline

        Steps:
        1. Load image
        2. Convert to grayscale
        3. Light denoising (Gaussian blur)

        Args:
            image_path: Path to input image

        Returns:
            Preprocessed image (numpy array)
        """
        logger.info("Starting minimal preprocessing (Surya-safe)")

        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"Could not load image from {image_path}")

        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        # Very light denoising (keep text structure intact)
        gray = cv2.GaussianBlur(gray, (3, 3), 0)

        logger.info("Minimal preprocessing completed")
        return gray

    def save_image(self, image, output_path):
        """Save preprocessed image"""
        cv2.imwrite(output_path, image)
        logger.info(f"Image saved to {output_path}")


# Utility function
def quick_preprocess(image_path, output_path=None):
    preprocessor = ImagePreprocessor()
    result = preprocessor.preprocess(image_path)

    if output_path:
        preprocessor.save_image(result, output_path)

    return result


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        input_path = sys.argv[1]
        output_path = sys.argv[2] if len(sys.argv) > 2 else "preprocessed_output.jpg"

        print(f"Processing {input_path} ...")
        quick_preprocess(input_path, output_path)
        print(f"Saved to {output_path}")
    else:
        print("Usage: python preprocessing.py <input_image> [output_image]")
