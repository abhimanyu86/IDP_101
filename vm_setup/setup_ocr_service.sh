#!/bin/bash
# =============================================================================
# OCR Service Setup Script for GCP VM
# =============================================================================
# Run this script on your GCP VM (34.14.218.171) to set up the OCR service
#
# Prerequisites:
#   - VM must have GPU (NVIDIA)
#   - CUDA drivers installed
#   - Python 3.10+ installed
#
# Usage:
#   chmod +x setup_ocr_service.sh
#   ./setup_ocr_service.sh
# =============================================================================

set -e  # Exit on error

echo "=========================================="
echo "OCR Service Setup for GCP VM"
echo "=========================================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if running as root
if [ "$EUID" -eq 0 ]; then
    echo -e "${YELLOW}Warning: Running as root. Consider running as regular user.${NC}"
fi

# Step 1: Check GPU
echo ""
echo "Step 1: Checking GPU..."
if command -v nvidia-smi &> /dev/null; then
    nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
    echo -e "${GREEN}✓ GPU detected${NC}"
else
    echo -e "${RED}✗ nvidia-smi not found. GPU drivers may not be installed.${NC}"
    echo "Install NVIDIA drivers first, then re-run this script."
    exit 1
fi

# Step 2: Check Python
echo ""
echo "Step 2: Checking Python..."
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version)
    echo -e "${GREEN}✓ $PYTHON_VERSION${NC}"
else
    echo -e "${RED}✗ Python3 not found${NC}"
    exit 1
fi

# Step 3: Create virtual environment (optional but recommended)
echo ""
echo "Step 3: Setting up environment..."

# Check if venv exists
if [ -d "$HOME/ocr_venv" ]; then
    echo "Virtual environment already exists at ~/ocr_venv"
    source $HOME/ocr_venv/bin/activate
else
    echo "Creating virtual environment..."
    python3 -m venv $HOME/ocr_venv
    source $HOME/ocr_venv/bin/activate
    echo -e "${GREEN}✓ Virtual environment created${NC}"
fi

# Step 4: Install dependencies
echo ""
echo "Step 4: Installing dependencies..."
pip install --upgrade pip

# Install PyTorch with CUDA support
echo "Installing PyTorch with CUDA..."
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121

# Install Surya OCR and Flask
echo "Installing Surya OCR..."
pip install surya-ocr

echo "Installing Flask..."
pip install flask

echo -e "${GREEN}✓ Dependencies installed${NC}"

# Step 5: Verify CUDA in PyTorch
echo ""
echo "Step 5: Verifying CUDA..."
python3 -c "import torch; print(f'CUDA available: {torch.cuda.is_available()}'); print(f'GPU: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else \"None\"}')"

# Step 6: Copy OCR service file
echo ""
echo "Step 6: Setting up OCR service..."

# Create directory
mkdir -p $HOME/ocr_service

# The ocr_service.py should already be in the same directory as this script
# or you can copy it manually
if [ -f "ocr_service.py" ]; then
    cp ocr_service.py $HOME/ocr_service/
    echo -e "${GREEN}✓ OCR service file copied${NC}"
else
    echo -e "${YELLOW}Warning: ocr_service.py not found in current directory${NC}"
    echo "Please copy ocr_service.py to $HOME/ocr_service/ manually"
fi

# Step 7: Create systemd service (optional)
echo ""
echo "Step 7: Creating systemd service..."

sudo tee /etc/systemd/system/ocr-service.service > /dev/null << EOF
[Unit]
Description=Surya OCR Service
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$HOME/ocr_service
Environment="PATH=$HOME/ocr_venv/bin:/usr/local/bin:/usr/bin:/bin"
ExecStart=$HOME/ocr_venv/bin/python ocr_service.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
echo -e "${GREEN}✓ Systemd service created${NC}"

# Step 8: Configure firewall
echo ""
echo "Step 8: Configuring firewall..."
if command -v ufw &> /dev/null; then
    sudo ufw allow 8000/tcp
    echo -e "${GREEN}✓ UFW firewall rule added for port 8000${NC}"
else
    echo -e "${YELLOW}UFW not installed. Make sure port 8000 is open in GCP firewall.${NC}"
fi

# Done
echo ""
echo "=========================================="
echo -e "${GREEN}Setup Complete!${NC}"
echo "=========================================="
echo ""
echo "To start the OCR service manually:"
echo "  source ~/ocr_venv/bin/activate"
echo "  cd ~/ocr_service"
echo "  python ocr_service.py"
echo ""
echo "To start as a system service:"
echo "  sudo systemctl start ocr-service"
echo "  sudo systemctl enable ocr-service  # Auto-start on boot"
echo ""
echo "To check service status:"
echo "  sudo systemctl status ocr-service"
echo ""
echo "To view logs:"
echo "  sudo journalctl -u ocr-service -f"
echo ""
echo "Test the service:"
echo "  curl http://localhost:8000/api/health"
echo ""
echo "=========================================="
