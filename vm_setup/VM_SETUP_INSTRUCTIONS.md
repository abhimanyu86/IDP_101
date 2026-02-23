# VM Setup Instructions for Remote OCR Service

## Overview

This guide will help you set up Surya OCR on your GCP VM (34.93.22.47) to run alongside your existing Ollama LLM service. The OCR will use the GPU for fast processing.

**Current Setup:**
- VM IP: `34.93.22.47`
- Ollama LLM: Port `11434` (already running)
- OCR Service: Port `8000` (to be set up)

---

## Step 1: SSH into Your VM

```bash
gcloud compute ssh document-llm-server --zone=asia-south1-a
```

Or if you have SSH keys configured:
```bash
ssh your_username@34.93.22.47
```

---

## Step 2: Check GPU is Available

```bash
nvidia-smi
```

You should see your GPU listed. If not, GPU drivers need to be installed first.

---

## Step 3: Install Dependencies

```bash
# Update pip
pip install --upgrade pip

# Install PyTorch with CUDA support (if not already installed)
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121

# Install Surya OCR
pip install surya-ocr

# Install Flask for the HTTP server
pip install flask
```

---

## Step 4: Create the OCR Service Directory

```bash
mkdir -p ~/ocr_service
cd ~/ocr_service
```

---

## Step 5: Create the OCR Service File

Create the file `~/ocr_service/ocr_service.py`:

```bash
cat > ~/ocr_service/ocr_service.py << 'ENDOFFILE'
"""
Remote Surya OCR Service
"""
from flask import Flask, request, jsonify
from PIL import Image
import base64
import io
import torch
import logging
import time

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = Flask(__name__)

det_model = None
det_processor = None
rec_model = None
rec_processor = None
run_ocr_func = None
models_loaded = False

def load_models():
    global det_model, det_processor, rec_model, rec_processor, run_ocr_func, models_loaded

    logger.info("Loading Surya OCR models...")

    from surya.ocr import run_ocr
    from surya.model.detection.segformer import load_model as load_det_model, load_processor as load_det_processor
    from surya.model.recognition.model import load_model as load_rec_model
    from surya.model.recognition.processor import load_processor as load_rec_processor

    det_processor = load_det_processor()
    det_model = load_det_model()
    rec_processor = load_rec_processor()
    rec_model = load_rec_model()
    run_ocr_func = run_ocr

    device = next(det_model.parameters()).device
    logger.info(f"Models loaded on: {device}")
    logger.info(f"CUDA: {torch.cuda.is_available()}")
    if torch.cuda.is_available():
        logger.info(f"GPU: {torch.cuda.get_device_name(0)}")

    models_loaded = True
    logger.info("OCR Service ready!")

@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({
        'status': 'ok' if models_loaded else 'error',
        'gpu': torch.cuda.is_available(),
        'gpu_name': torch.cuda.get_device_name(0) if torch.cuda.is_available() else None
    })

@app.route('/api/ocr', methods=['POST'])
def ocr_endpoint():
    if not models_loaded:
        return jsonify({'error': 'Models not loaded'}), 503

    start_time = time.time()

    try:
        data = request.json
        image_b64 = data['image']
        languages = data.get('languages', ['en', 'hi'])

        image_bytes = base64.b64decode(image_b64)
        image = Image.open(io.BytesIO(image_bytes)).convert('RGB')

        logger.info(f"Processing {image.size[0]}x{image.size[1]} image...")

        predictions = run_ocr_func(
            [image], [languages],
            det_model, det_processor,
            rec_model, rec_processor
        )

        if not predictions:
            return jsonify({'text': '', 'lines': [], 'confidence': 0.0})

        result = predictions[0]
        lines = []

        if hasattr(result, 'text_lines') and result.text_lines:
            for line in result.text_lines:
                conf = float(line.confidence) if hasattr(line, 'confidence') else 1.0
                if conf != conf: conf = 0.0
                lines.append({
                    'text': line.text,
                    'confidence': conf,
                    'bbox': line.bbox if hasattr(line, 'bbox') else None
                })

        full_text = '\n'.join([l['text'] for l in lines])
        avg_conf = sum(l['confidence'] for l in lines) / len(lines) if lines else 0.0

        proc_time = int((time.time() - start_time) * 1000)
        logger.info(f"Extracted {len(lines)} lines in {proc_time}ms")

        return jsonify({
            'text': full_text,
            'lines': lines,
            'confidence': avg_conf,
            'processing_time_ms': proc_time
        })

    except Exception as e:
        logger.error(f"Error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/', methods=['GET'])
def index():
    return jsonify({'service': 'Surya OCR', 'gpu': torch.cuda.is_available()})

if __name__ == '__main__':
    load_models()
    app.run(host='0.0.0.0', port=8000, threaded=True)
ENDOFFILE
```

---

## Step 6: Open Port 8000 in GCP Firewall

Run this from your **local machine** (not the VM):

```bash
gcloud compute firewall-rules create allow-ocr-service \
    --allow tcp:8000 \
    --source-ranges 0.0.0.0/0 \
    --description "Allow OCR service on port 8000"
```

Or open port 8000 via the GCP Console:
1. Go to VPC Network > Firewall
2. Create a new rule
3. Allow TCP port 8000 from 0.0.0.0/0

---

## Step 7: Start the OCR Service

On the VM:

```bash
cd ~/ocr_service
python ocr_service.py
```

You should see:
```
Loading Surya OCR models...
Models loaded on: cuda:0
CUDA: True
GPU: NVIDIA T4 (or your GPU name)
OCR Service ready!
Starting OCR service on 0.0.0.0:8000
```

---

## Step 8: Test the Service

From your **local machine**, test the health endpoint:

```bash
curl http://34.93.22.47:8000/api/health
```

Expected response:
```json
{"status": "ok", "gpu": true, "gpu_name": "NVIDIA T4"}
```

---

## Step 9: Run as Background Service (Optional)

To keep the OCR service running even after you disconnect:

### Option A: Using screen
```bash
screen -S ocr
cd ~/ocr_service
python ocr_service.py
# Press Ctrl+A, then D to detach
```

To reconnect: `screen -r ocr`

### Option B: Using systemd (recommended for production)

Create the service file:
```bash
sudo tee /etc/systemd/system/ocr-service.service << EOF
[Unit]
Description=Surya OCR Service
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=/home/$USER/ocr_service
ExecStart=/usr/bin/python3 /home/$USER/ocr_service/ocr_service.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF
```

Enable and start:
```bash
sudo systemctl daemon-reload
sudo systemctl enable ocr-service
sudo systemctl start ocr-service
```

Check status:
```bash
sudo systemctl status ocr-service
```

View logs:
```bash
sudo journalctl -u ocr-service -f
```

---

## Step 10: Test from Your Local Machine

Run the batch processor:

```bash
cd D:\IDP_101
python batch_processor.py "D:\IDP_101\data\Matriculation"
```

You should see:
```
INFO:ocr_engine:Connecting to remote OCR server at http://34.93.22.47:8000...
INFO:ocr_engine:✓ Connected to remote OCR server (GPU: NVIDIA T4)
INFO:ocr_engine:Using REMOTE Surya OCR engine (GPU accelerated)
```

---

## Troubleshooting

### Connection Refused
- Check if OCR service is running: `curl http://localhost:8000/api/health` (on VM)
- Check firewall: `sudo ufw status` or GCP firewall rules
- Check if port 8000 is listening: `netstat -tlnp | grep 8000`

### Out of Memory on VM
- Check GPU memory: `nvidia-smi`
- The OCR service needs ~2-4GB GPU memory
- Make sure Ollama isn't using all GPU memory

### Models Not Loading
- Verify CUDA: `python -c "import torch; print(torch.cuda.is_available())"`
- Check PyTorch version matches CUDA version

### Slow Performance
- Verify GPU is being used (not CPU)
- Check `processing_time_ms` in OCR response - should be <2000ms per page

---

## Architecture After Setup

```
Your Local Machine                    GCP VM (34.93.22.47)
==================                    ======================

PDF Files
    │
    ├──────────────────────────────────→ OCR Service (:8000)
    │   (sends image as base64)              │ [GPU]
    │                                        │
    │   ←────────────────────────────────────┘
    │   (receives extracted text)
    │
    ├──────────────────────────────────→ Ollama LLM (:11434)
    │   (sends OCR text for extraction)      │ [GPU]
    │                                        │
    │   ←────────────────────────────────────┘
    │   (receives structured fields)
    │
    ▼
Excel File Updated
```

Both OCR and LLM now run on the GPU, freeing your local machine from heavy processing!
