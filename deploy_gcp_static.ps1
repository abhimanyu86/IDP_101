# ============================================================================
# GCP DEPLOYMENT SCRIPT FOR WINDOWS (PowerShell)
# For Document Processing with Qwen2.5:32b in Mumbai
# ============================================================================

# Configuration
$VM_NAME = "document-llm-server"
$ZONE = "asia-south1-a"
$REGION = "asia-south1"
$MACHINE_TYPE = "n1-highmem-8"
$DISK_SIZE = "150GB"
$MODEL_NAME = "qwen2.5:32b"
$STATIC_IP_NAME = "ollama-static-ip"

Write-Host "============================================" -ForegroundColor Blue
Write-Host "GCP DEPLOYMENT - WINDOWS VERSION" -ForegroundColor Blue
Write-Host "Document Processing - Mumbai" -ForegroundColor Blue
Write-Host "============================================" -ForegroundColor Blue
Write-Host ""

# Get user's IP
Write-Host "Getting your IP address..." -ForegroundColor Yellow
$MY_IP = (Invoke-WebRequest -Uri "https://ifconfig.me" -UseBasicParsing).Content.Trim()
Write-Host "Your IP: $MY_IP" -ForegroundColor Green
Write-Host ""

# Confirm
$confirm = Read-Host "Continue with deployment? (y/n)"
if ($confirm -ne "y") {
    Write-Host "Deployment cancelled." -ForegroundColor Red
    exit
}

Write-Host ""
Write-Host "============================================" -ForegroundColor Blue
Write-Host "STEP 1: RESERVE STATIC IP" -ForegroundColor Blue
Write-Host "============================================" -ForegroundColor Blue
Write-Host ""

# Check if static IP exists
$ipExists = gcloud compute addresses describe $STATIC_IP_NAME --region=$REGION 2>$null
if ($LASTEXITCODE -eq 0) {
    Write-Host "Static IP already exists!" -ForegroundColor Yellow
    $STATIC_IP = gcloud compute addresses describe $STATIC_IP_NAME --region=$REGION --format="get(address)"
    Write-Host "Existing IP: $STATIC_IP" -ForegroundColor Green
} else {
    Write-Host "Reserving new static IP..." -ForegroundColor Yellow
    gcloud compute addresses create $STATIC_IP_NAME --region=$REGION
    $STATIC_IP = gcloud compute addresses describe $STATIC_IP_NAME --region=$REGION --format="get(address)"
    Write-Host "Reserved IP: $STATIC_IP" -ForegroundColor Green
}

Write-Host ""
Write-Host "============================================" -ForegroundColor Green
Write-Host "STATIC IP: $STATIC_IP" -ForegroundColor Green
Write-Host "This IP will NEVER change!" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Green
Write-Host ""

Write-Host "============================================" -ForegroundColor Blue
Write-Host "STEP 2: CREATE VM INSTANCE" -ForegroundColor Blue
Write-Host "============================================" -ForegroundColor Blue
Write-Host ""

# Create startup script
$STARTUP_SCRIPT = @"
#!/bin/bash
apt-get update
curl -fsSL https://ollama.com/install.sh | sh
useradd -r -s /bin/false -U -m -d /usr/share/ollama ollama 2>/dev/null || true

cat > /etc/systemd/system/ollama.service <<EOF
[Unit]
Description=Ollama Service
After=network-online.target

[Service]
ExecStart=/usr/local/bin/ollama serve
User=ollama
Group=ollama
Restart=always
RestartSec=3
Environment="OLLAMA_HOST=0.0.0.0:11434"

[Install]
WantedBy=default.target
EOF

systemctl daemon-reload
systemctl enable ollama
systemctl start ollama
sleep 10
sudo -u ollama /usr/local/bin/ollama pull $MODEL_NAME
"@

# Save to temp file
$tempScript = [System.IO.Path]::GetTempFileName()
$STARTUP_SCRIPT | Out-File -FilePath $tempScript -Encoding ASCII

Write-Host "Creating VM in Mumbai (asia-south1-a)..." -ForegroundColor Yellow
Write-Host "Machine Type: $MACHINE_TYPE (8 vCPU, 52GB RAM)" -ForegroundColor Yellow
Write-Host ""

gcloud compute instances create $VM_NAME `
    --zone=$ZONE `
    --machine-type=$MACHINE_TYPE `
    --boot-disk-size=$DISK_SIZE `
    --boot-disk-type=pd-ssd `
    --image-family=ubuntu-2204-lts `
    --image-project=ubuntu-os-cloud `
    --tags=ollama-server `
    --address=$STATIC_IP `
    --metadata-from-file=startup-script=$tempScript `
    --labels=env=production,data=sensitive,region=india

Remove-Item $tempScript

Write-Host "VM created successfully!" -ForegroundColor Green
Write-Host ""

Write-Host "============================================" -ForegroundColor Blue
Write-Host "STEP 3: CONFIGURE FIREWALL" -ForegroundColor Blue
Write-Host "============================================" -ForegroundColor Blue
Write-Host ""

# Delete existing rule if present
gcloud compute firewall-rules delete allow-ollama-secure --quiet 2>$null

Write-Host "Creating secure firewall rule..." -ForegroundColor Yellow
Write-Host "Allowed IP: $MY_IP/32 (ONLY YOUR IP)" -ForegroundColor Yellow

gcloud compute firewall-rules create allow-ollama-secure `
    --allow=tcp:11434 `
    --source-ranges="$MY_IP/32" `
    --target-tags=ollama-server `
    --description="Ollama API - RESTRICTED to authorized IP only"

Write-Host "Firewall configured!" -ForegroundColor Green
Write-Host ""

Write-Host "============================================" -ForegroundColor Blue
Write-Host "STEP 4: WAITING FOR MODEL DOWNLOAD" -ForegroundColor Blue
Write-Host "============================================" -ForegroundColor Blue
Write-Host ""

Write-Host "Ollama is installing and downloading $MODEL_NAME..." -ForegroundColor Yellow
Write-Host "This takes 15-30 minutes. Please wait..." -ForegroundColor Yellow
Write-Host ""

# Wait for Ollama to start
Write-Host "Checking if Ollama is ready..." -ForegroundColor Yellow
$attempts = 0
$maxAttempts = 60

while ($attempts -lt $maxAttempts) {
    try {
        $response = Invoke-WebRequest -Uri "http://$STATIC_IP`:11434/api/tags" -TimeoutSec 5 -UseBasicParsing -ErrorAction SilentlyContinue
        
        if ($response.StatusCode -eq 200) {
            $json = $response.Content | ConvertFrom-Json
            if ($json.models.name -contains $MODEL_NAME) {
                Write-Host "Model is ready!" -ForegroundColor Green
                break
            } else {
                Write-Host "Model still downloading... (attempt $attempts/$maxAttempts)" -ForegroundColor Yellow
            }
        }
    } catch {
        Write-Host "Waiting for Ollama to start... (attempt $attempts/$maxAttempts)" -ForegroundColor Yellow
    }
    
    $attempts++
    Start-Sleep -Seconds 30
}

if ($attempts -ge $maxAttempts) {
    Write-Host "Model download taking longer than expected" -ForegroundColor Yellow
    Write-Host "Check manually: http://$STATIC_IP`:11434/api/tags" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "============================================" -ForegroundColor Blue
Write-Host "STEP 5: CREATE LOCAL CONFIGURATION" -ForegroundColor Blue
Write-Host "============================================" -ForegroundColor Blue
Write-Host ""

# Create .env file
$envContent = @"
# ============================================================================
# LLM CONFIGURATION - GCP Mumbai with Static IP
# ============================================================================

# LLM Settings
LLM_MODEL=qwen2.5:32b
OLLAMA_URL=http://$STATIC_IP`:11434
LLM_TEMPERATURE=0.05
LLM_MAX_TOKENS=2000
LLM_TIMEOUT=600

# Batch Processing
BATCH_WORKERS=2

# File Paths
UPLOAD_FOLDER=./uploads
OUTPUT_FOLDER=./outputs
TEMP_FOLDER=./temp

# ============================================================================
# STATIC IP: $STATIC_IP (NEVER CHANGES!)
# Zone: $ZONE (Mumbai, India)
# Model: $MODEL_NAME
# ============================================================================
"@

$envContent | Out-File -FilePath ".env" -Encoding UTF8
Write-Host "Created .env file" -ForegroundColor Green

# Create connection info
$infoContent = @"
================================================================================
GCP VM CONNECTION INFORMATION
================================================================================

VM Details:
-----------
Name:           $VM_NAME
Zone:           $ZONE (Mumbai, India)
Static IP:      $STATIC_IP (PERMANENT)
Machine Type:   $MACHINE_TYPE

Ollama Details:
---------------
Model:          $MODEL_NAME
Endpoint:       http://$STATIC_IP`:11434
Status Check:   http://$STATIC_IP`:11434/api/tags

Security:
---------
Firewall:       RESTRICTED to IP: $MY_IP
Data Location:  Mumbai, India

Useful Commands:
----------------
# Start VM
gcloud compute instances start $VM_NAME --zone=$ZONE

# Stop VM (saves money!)
gcloud compute instances stop $VM_NAME --zone=$ZONE

# Check status
gcloud compute instances describe $VM_NAME --zone=$ZONE

# Update firewall if IP changes
gcloud compute firewall-rules update allow-ollama-secure --source-ranges=NEW_IP/32

================================================================================
"@

$infoContent | Out-File -FilePath "GCP_CONNECTION_INFO.txt" -Encoding UTF8
Write-Host "Created GCP_CONNECTION_INFO.txt" -ForegroundColor Green

Write-Host ""
Write-Host "============================================" -ForegroundColor Green
Write-Host "DEPLOYMENT COMPLETE!" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Green
Write-Host ""
Write-Host "Static IP: $STATIC_IP" -ForegroundColor Cyan
Write-Host ""
Write-Host "Files created:" -ForegroundColor Yellow
Write-Host "  - .env" -ForegroundColor White
Write-Host "  - GCP_CONNECTION_INFO.txt" -ForegroundColor White
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "  1. Test: python test_connection.py" -ForegroundColor White
Write-Host "  2. Process: python batch_processor.py /path/to/docs" -ForegroundColor White
Write-Host "  3. Stop VM: gcloud compute instances stop $VM_NAME --zone=$ZONE" -ForegroundColor White
Write-Host ""
Write-Host "IMPORTANT: Stop the VM when not in use to save money!" -ForegroundColor Red
Write-Host ""