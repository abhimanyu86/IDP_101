from flask import Flask, request, jsonify
from PIL import Image
import base64, io, torch, logging, time, gc
import threading

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
app = Flask(__name__)

# Maximum image dimension to prevent GPU OOM errors
MAX_DIMENSION = 1200

# Memory threshold - trigger cleanup if GPU memory exceeds this (in GB)
# T4 has 16GB, keep threshold at 12GB for safety
GPU_MEMORY_THRESHOLD_GB = 12.0

# Maximum batch size for batch OCR (T4 with 16GB can handle ~3 images safely)
MAX_BATCH_SIZE = 3

# Request semaphore - prevent concurrent OCR requests (GPU can only handle one at a time efficiently)
ocr_semaphore = threading.Semaphore(1)

# Request counter for periodic deep cleanup
request_counter = 0
DEEP_CLEANUP_INTERVAL = 50  # Deep cleanup every N requests

det_model = det_processor = rec_model = rec_processor = run_ocr_func = None
models_loaded = False

def load_models():
    global det_model, det_processor, rec_model, rec_processor, run_ocr_func, models_loaded
    logger.info("Loading Surya OCR models...")
    from surya.ocr import run_ocr
    from surya.model.detection.model import load_model as load_det_model, load_processor as load_det_processor
    from surya.model.recognition.model import load_model as load_rec_model
    from surya.model.recognition.processor import load_processor as load_rec_processor
    det_processor = load_det_processor()
    det_model = load_det_model()
    rec_processor = load_rec_processor()
    rec_model = load_rec_model()
    run_ocr_func = run_ocr
    models_loaded = True
    logger.info(f"Models loaded on: {next(det_model.parameters()).device}")

def resize_image_if_needed(image, max_dim=MAX_DIMENSION):
    """Resize image if any dimension exceeds max_dim to prevent GPU OOM"""
    width, height = image.size
    if width <= max_dim and height <= max_dim:
        return image, False

    # Calculate new size maintaining aspect ratio
    if width > height:
        new_width = max_dim
        new_height = int(height * (max_dim / width))
    else:
        new_height = max_dim
        new_width = int(width * (max_dim / height))

    logger.info(f"Resizing image from {width}x{height} to {new_width}x{new_height}")
    return image.resize((new_width, new_height), Image.LANCZOS), True

def clear_gpu_memory(force_deep=False):
    """
    Clear GPU memory cache to prevent fragmentation.

    Args:
        force_deep: If True, perform aggressive cleanup including Python GC
    """
    # Always collect Python garbage first
    gc.collect()

    if torch.cuda.is_available():
        # Synchronize to ensure all GPU operations are complete
        torch.cuda.synchronize()

        # Clear the cache
        torch.cuda.empty_cache()

        if force_deep:
            # Force a second GC pass for circular references
            gc.collect()
            torch.cuda.empty_cache()

            # Log memory state after deep cleanup
            allocated = torch.cuda.memory_allocated(0) / 1e9
            cached = torch.cuda.memory_reserved(0) / 1e9
            logger.info(f"Deep cleanup done. GPU memory - Allocated: {allocated:.2f}GB, Cached: {cached:.2f}GB")


def check_memory_threshold():
    """Check if GPU memory usage exceeds threshold and cleanup if needed."""
    if not torch.cuda.is_available():
        return

    allocated = torch.cuda.memory_allocated(0) / 1e9
    if allocated > GPU_MEMORY_THRESHOLD_GB:
        logger.warning(f"GPU memory {allocated:.2f}GB exceeds threshold {GPU_MEMORY_THRESHOLD_GB}GB. Forcing deep cleanup.")
        clear_gpu_memory(force_deep=True)

@app.route("/api/health")
def health():
    gpu_mem = None
    if torch.cuda.is_available():
        total = torch.cuda.get_device_properties(0).total_memory / 1e9
        allocated = torch.cuda.memory_allocated(0) / 1e9
        cached = torch.cuda.memory_reserved(0) / 1e9
        gpu_mem = {
            "total_gb": round(total, 2),
            "allocated_gb": round(allocated, 2),
            "cached_gb": round(cached, 2),
            "free_gb": round(total - cached, 2),
            "utilization_pct": round((allocated / total) * 100, 1)
        }
    return jsonify({
        "status": "ok" if models_loaded else "error",
        "gpu": torch.cuda.is_available(),
        "gpu_name": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
        "gpu_memory": gpu_mem,
        "requests_processed": request_counter,
        "memory_threshold_gb": GPU_MEMORY_THRESHOLD_GB,
        "max_batch_size": MAX_BATCH_SIZE
    })


@app.route("/api/cleanup", methods=["POST"])
def force_cleanup():
    """Endpoint to manually trigger deep memory cleanup."""
    logger.info("Manual deep cleanup triggered")
    clear_gpu_memory(force_deep=True)

    gpu_mem = None
    if torch.cuda.is_available():
        gpu_mem = {
            "allocated_gb": round(torch.cuda.memory_allocated(0) / 1e9, 2),
            "cached_gb": round(torch.cuda.memory_reserved(0) / 1e9, 2)
        }

    return jsonify({
        "status": "cleanup_complete",
        "gpu_memory_after": gpu_mem
    })


@app.route("/api/ocr/batch", methods=["POST"])
def ocr_batch_endpoint():
    """
    Batch OCR endpoint - process multiple images in a single GPU call.

    Request format:
    {
        "images": ["base64_image1", "base64_image2", ...],
        "languages": ["en", "hi"]  // optional, applies to all images
    }

    Response format:
    {
        "results": [
            {"text": "...", "lines": [...], "confidence": 0.95},
            {"text": "...", "lines": [...], "confidence": 0.92},
            ...
        ],
        "batch_size": 3,
        "processing_time_ms": 2500
    }
    """
    global request_counter

    if not models_loaded:
        return jsonify({"error": "Models not loaded"}), 503

    # Acquire semaphore
    acquired = ocr_semaphore.acquire(timeout=180)  # 3 minute timeout for batch
    if not acquired:
        return jsonify({"error": "Server busy, request timed out"}), 503

    # Track objects for cleanup
    images = []
    buffers = []
    predictions = None
    start_time = time.time()

    try:
        data = request.json
        images_b64 = data.get("images", [])
        languages = data.get("languages", ["en", "hi"])

        if not images_b64:
            return jsonify({"error": "No images provided"}), 400

        # Limit batch size to prevent OOM
        if len(images_b64) > MAX_BATCH_SIZE:
            logger.warning(f"Batch size {len(images_b64)} exceeds max {MAX_BATCH_SIZE}, truncating")
            images_b64 = images_b64[:MAX_BATCH_SIZE]

        logger.info(f"Processing batch of {len(images_b64)} images")

        # Decode and preprocess all images
        resize_info = []
        for idx, img_b64 in enumerate(images_b64):
            image_bytes = base64.b64decode(img_b64)
            buf = io.BytesIO(image_bytes)
            buffers.append(buf)

            img = Image.open(buf).convert("RGB")
            original_size = img.size
            img, was_resized = resize_image_if_needed(img)
            images.append(img)
            resize_info.append({
                "original_size": original_size,
                "processed_size": img.size,
                "resized": was_resized
            })
            logger.info(f"  Image {idx+1}: {img.size[0]}x{img.size[1]} (resized: {was_resized})")

        # Run batch OCR with no_grad
        with torch.no_grad():
            # Surya expects list of images and list of language lists
            lang_lists = [languages] * len(images)
            predictions = run_ocr_func(images, lang_lists, det_model, det_processor, rec_model, rec_processor)

        # Extract results for each image
        results = []
        for idx, pred in enumerate(predictions):
            if not pred or not pred.text_lines:
                results.append({
                    "text": "",
                    "lines": [],
                    "confidence": 0.0,
                    **resize_info[idx]
                })
            else:
                lines = []
                for line in pred.text_lines:
                    conf = float(getattr(line, "confidence", 1.0))
                    if conf != conf:  # NaN check
                        conf = 0.0
                    lines.append({"text": line.text, "confidence": conf})

                text = "\n".join([l["text"] for l in lines])
                avg_conf = sum(l["confidence"] for l in lines) / len(lines) if lines else 0

                results.append({
                    "text": text,
                    "lines": lines,
                    "confidence": avg_conf,
                    **resize_info[idx]
                })

        processing_time = int((time.time() - start_time) * 1000)
        logger.info(f"Batch OCR completed: {len(results)} images in {processing_time}ms")

        return jsonify({
            "results": results,
            "batch_size": len(results),
            "processing_time_ms": processing_time
        })

    except Exception as e:
        logger.error(f"Batch OCR error: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500

    finally:
        # Cleanup all images and buffers
        if predictions is not None:
            del predictions
        for img in images:
            img.close()
        images.clear()
        for buf in buffers:
            buf.close()
        buffers.clear()

        # Increment counter (count as batch_size requests)
        request_counter += len(images) if images else 1

        # Always deep cleanup after batch
        clear_gpu_memory(force_deep=True)
        check_memory_threshold()

        # Release semaphore
        ocr_semaphore.release()


@app.route("/api/ocr", methods=["POST"])
def ocr_endpoint():
    global request_counter

    if not models_loaded:
        return jsonify({"error": "Models not loaded"}), 503

    # Acquire semaphore to prevent concurrent GPU operations
    acquired = ocr_semaphore.acquire(timeout=120)  # 2 minute timeout
    if not acquired:
        return jsonify({"error": "Server busy, request timed out"}), 503

    # Track objects for cleanup
    image = None
    original_image = None
    predictions = None
    image_buffer = None

    try:
        data = request.json

        # Decode image with explicit buffer management
        image_bytes = base64.b64decode(data["image"])
        image_buffer = io.BytesIO(image_bytes)
        original_image = Image.open(image_buffer)
        image = original_image.convert("RGB")

        # Close original if different from converted
        if original_image is not image:
            original_image.close()
            original_image = None

        languages = data.get("languages", ["en", "hi"])

        # Resize large images to prevent OOM
        original_size = image.size
        image, was_resized = resize_image_if_needed(image)

        logger.info(f"Processing {image.size[0]}x{image.size[1]} image (resized: {was_resized})")

        # Run OCR with no_grad to prevent gradient tracking memory
        with torch.no_grad():
            predictions = run_ocr_func([image], [languages], det_model, det_processor, rec_model, rec_processor)

        # Extract results BEFORE cleanup
        if not predictions or not predictions[0].text_lines:
            result = {"text": "", "lines": [], "confidence": 0.0}
        else:
            lines = []
            for line in predictions[0].text_lines:
                conf = float(getattr(line, "confidence", 1.0))
                if conf != conf:  # NaN check
                    conf = 0.0
                lines.append({"text": line.text, "confidence": conf})

            text = "\n".join([l["text"] for l in lines])
            avg_conf = sum(l["confidence"] for l in lines) / len(lines) if lines else 0

            result = {
                "text": text,
                "lines": lines,
                "confidence": avg_conf,
                "resized": was_resized,
                "original_size": original_size,
                "processed_size": image.size
            }

        return jsonify(result)

    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500

    finally:
        # CRITICAL: Cleanup in finally block to ensure it always runs
        # Delete objects in reverse order of creation
        if predictions is not None:
            del predictions
        if image is not None:
            image.close()
            del image
        if original_image is not None:
            original_image.close()
            del original_image
        if image_buffer is not None:
            image_buffer.close()
            del image_buffer

        # Increment request counter
        request_counter += 1

        # Periodic deep cleanup
        if request_counter % DEEP_CLEANUP_INTERVAL == 0:
            logger.info(f"Request #{request_counter}: Performing periodic deep cleanup")
            clear_gpu_memory(force_deep=True)
        else:
            clear_gpu_memory()

        # Check memory threshold
        check_memory_threshold()

        # Release semaphore
        ocr_semaphore.release()

if __name__ == "__main__":
    logger.info("=" * 60)
    logger.info("SURYA OCR SERVICE - Starting")
    logger.info("=" * 60)

    load_models()

    # Clear any leftover memory from model loading
    clear_gpu_memory(force_deep=True)

    if torch.cuda.is_available():
        total = torch.cuda.get_device_properties(0).total_memory / 1e9
        allocated = torch.cuda.memory_allocated(0) / 1e9
        logger.info(f"GPU: {torch.cuda.get_device_name(0)}")
        logger.info(f"GPU Memory: {allocated:.2f}GB used / {total:.2f}GB total")
        logger.info(f"Memory threshold: {GPU_MEMORY_THRESHOLD_GB}GB")

    logger.info(f"Max image dimension: {MAX_DIMENSION}px")
    logger.info(f"Max batch size: {MAX_BATCH_SIZE} images")
    logger.info(f"Deep cleanup interval: Every {DEEP_CLEANUP_INTERVAL} requests")
    logger.info("=" * 60)
    logger.info("Endpoints:")
    logger.info("  POST /api/ocr       - Single image OCR")
    logger.info("  POST /api/ocr/batch - Batch OCR (up to 3 images)")
    logger.info("  GET  /api/health    - Health check")
    logger.info("  POST /api/cleanup   - Force memory cleanup")
    logger.info("=" * 60)
    logger.info("OCR Service ready on http://0.0.0.0:8000")
    logger.info("=" * 60)

    # Use threaded=False since we handle concurrency with semaphore
    # This prevents Flask from creating threads that could cause GPU memory issues
    app.run(host="0.0.0.0", port=8000, threaded=False)
