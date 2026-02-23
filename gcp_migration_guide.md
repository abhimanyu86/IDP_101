# Upgrading to Better LLM on GCP VM

## 🎯 Quick Summary

**Current Problem**: Your Qwen2:1.5b model is too small for accurate document extraction
**Solution**: Deploy Qwen2.5:14b (9x larger) on GCP VM
**Expected Improvement**: 60-70% → 85-90% accuracy
**Cost**: ~$192/month (or ~$0.24/hour if you stop when not using)

## 📊 Model Comparison

| Model | Size | RAM Needed | Accuracy | Speed | Monthly Cost |
|-------|------|------------|----------|-------|--------------|
| **qwen2:1.5b** (current) | 1.5B | 4GB | 60-70% | Fast (10s) | $0 (local) |
| **qwen2.5:14b** (recommended) | 14B | 20GB | 85-90% | Medium (30s) | ~$192 |
| **qwen2.5:32b** (max) | 32B | 40GB | 90-95% | Slow (60s) | ~$370 |

## 🚀 Quick Start (5 minutes to deploy)

### Option 1: Automated Deployment (Easiest)

```bash
# 1. Make script executable
chmod +x deploy_gcp.sh

# 2. Run deployment (takes 15-30 minutes)
./deploy_gcp.sh deploy

# 3. Wait for completion - it will create .env file automatically

# 4. Test connection
python3 llm_processor_gcp.py

# 5. Start processing!
python batch_processor.py /path/to/your/documents
```

### Option 2: Manual Deployment

```bash
# 1. Create VM
gcloud compute instances create document-llm-server \
    --zone=asia-south1-a \
    --machine-type=n1-highmem-4 \
    --boot-disk-size=100GB \
    --boot-disk-type=pd-ssd \
    --image-family=ubuntu-2204-lts \
    --image-project=ubuntu-os-cloud \
    --tags=ollama-server

# 2. Create firewall rule
gcloud compute firewall-rules create allow-ollama \
    --allow=tcp:11434 \
    --source-ranges=0.0.0.0/0 \
    --target-tags=ollama-server

# 3. SSH into VM
gcloud compute ssh document-llm-server --zone=asia-south1-a

# 4. Inside VM, install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# 5. Pull model (takes 10-20 minutes)
ollama pull qwen2.5:14b

# 6. Run as service
sudo systemctl enable ollama
sudo systemctl start ollama

# 7. Exit SSH and get VM IP
exit
gcloud compute instances describe document-llm-server \
    --zone=asia-south1-a \
    --format='get(networkInterfaces[0].accessConfigs[0].natIP)'
```

## 📝 Configuration

### Create `.env` file in your project root:

```bash
# .env
LLM_MODEL=qwen2.5:14b
OLLAMA_URL=http://YOUR_GCP_VM_IP:11434  # Replace with actual IP
LLM_TEMPERATURE=0.05
LLM_MAX_TOKENS=2000
LLM_TIMEOUT=300

BATCH_WORKERS=2
```

### Update your code to use config:

**Replace your current imports with:**

```python
# In batch_processor.py
from config import LLM_MODEL, OLLAMA_URL
from llm_processor_gcp import LLMProcessor

# Initialize processor
self.llm_processor = LLMProcessor(
    model_name=LLM_MODEL,
    ollama_url=OLLAMA_URL
)
```

## 🔍 Testing

### Test 1: Check Connection

```python
from llm_processor_gcp import test_connection
from config import OLLAMA_URL, LLM_MODEL

test_connection(OLLAMA_URL, LLM_MODEL)
```

Expected output:
```
========================================
OLLAMA CONNECTION TEST
========================================
Connecting to Ollama at: http://34.93.xxx.xxx:11434
✓ Connected to Ollama (REMOTE)
✓ Model available: qwen2.5:14b
  Model size: 8.9 GB
✓ Connection successful!
```

### Test 2: Process Sample Document

```python
from llm_processor_gcp import LLMProcessor
from config import LLM_MODEL, OLLAMA_URL

processor = LLMProcessor(
    model_name=LLM_MODEL,
    ollama_url=OLLAMA_URL
)

test_text = """
WEST BENGAL MEDICAL COUNCIL
Registration No. 74546 dated 17-05-2016
Name: MODAK, DR. PARADARSHI
Father's Name: BISWANATH MODAK
VALID TILL: 31.12.2026
"""

result = processor.process_document(test_text, "Professional Registration")
print(result)
```

### Test 3: Batch Processing

```bash
# Process a folder
python batch_processor.py /path/to/professional_registration

# Or use test script
python test_batch.py /path/to/folder
```

## 💰 Cost Management

### Save Money by Stopping VM When Not in Use

```bash
# Stop VM (stops charging for compute)
./deploy_gcp.sh stop

# Start VM when needed
./deploy_gcp.sh start

# Check status
./deploy_gcp.sh status
```

### Cost Breakdown

**n1-highmem-4 (for 14b model)**:
- Compute: $0.2368/hour = $175/month (24/7)
- Disk (100GB SSD): $17/month
- Total if running 24/7: ~$192/month

**Cost-saving strategies**:
- Stop when not processing: Only ~$17/month for storage
- Use for 8 hours/day: ~$58 compute + $17 storage = $75/month
- Process in batches: Run once/week = ~$10/month

### Using Preemptible VMs (70% cheaper)

```bash
# Add --preemptible flag when creating
gcloud compute instances create document-llm-server \
    --preemptible \
    --machine-type=n1-highmem-4 \
    # ... other flags

# Cost: ~$0.07/hour instead of $0.24/hour
# Caveat: Can be terminated by GCP (max 24hr runtime)
```

## 🔧 Troubleshooting

### Issue: Connection Timeout

```bash
# 1. Check VM is running
gcloud compute instances list

# 2. Check firewall
gcloud compute firewall-rules list | grep ollama

# 3. SSH and check Ollama service
gcloud compute ssh document-llm-server --zone=asia-south1-a
sudo systemctl status ollama
```

### Issue: Model Not Found

```bash
# SSH into VM
gcloud compute ssh document-llm-server --zone=asia-south1-a

# Check available models
ollama list

# Pull model if missing
ollama pull qwen2.5:14b

# Restart service
sudo systemctl restart ollama
```

### Issue: Slow Performance

```python
# Increase timeout in config.py
LLM_TIMEOUT=600  # 10 minutes

# Or in code
processor = LLMProcessor(
    model_name="qwen2.5:14b",
    ollama_url=OLLAMA_URL,
    timeout=600
)
```

### Issue: Out of Memory

```bash
# Upgrade to larger VM
gcloud compute instances set-machine-type document-llm-server \
    --zone=asia-south1-a \
    --machine-type=n1-highmem-8
```

## 📈 Performance Monitoring

### Check VM Resource Usage

```bash
# SSH into VM
gcloud compute ssh document-llm-server --zone=asia-south1-a

# Monitor in real-time
htop

# Check memory usage
free -h

# Check disk usage
df -h
```

### View Ollama Logs

```bash
# Real-time logs
./deploy_gcp.sh logs

# Or manually
gcloud compute ssh document-llm-server --zone=asia-south1-a
sudo journalctl -u ollama -f
```

## 🔒 Security Best Practices

### 1. Restrict Firewall to Your IP

```bash
# Update firewall rule to only allow your IP
gcloud compute firewall-rules update allow-ollama \
    --source-ranges=YOUR_PUBLIC_IP/32
```

### 2. Use Internal IP (if running code on GCP)

If your Python code runs on another GCP VM in the same region:

```python
# Use internal IP instead
OLLAMA_URL = "http://10.x.x.x:11434"  # Internal IP from VM details
```

### 3. Set Up VPN

For production:
- Use Cloud VPN
- Access Ollama only through VPN
- No public internet access

## 🎓 Advanced: Multiple Models

You can run multiple models on the same VM:

```bash
# SSH into VM
gcloud compute ssh document-llm-server --zone=asia-south1-a

# Pull multiple models
ollama pull qwen2.5:14b
ollama pull qwen2.5:7b   # Faster, for simple docs
ollama pull mixtral:8x7b  # Alternative

# Use different models for different doc types
```

In your code:

```python
# Use 7b for simple documents
if doc_type == "Aadhaar":
    processor = LLMProcessor("qwen2.5:7b", OLLAMA_URL)
else:
    processor = LLMProcessor("qwen2.5:14b", OLLAMA_URL)
```

## 📚 Migration Checklist

- [ ] Deploy GCP VM with deploy_gcp.sh
- [ ] Create .env file with VM IP
- [ ] Copy config.py to your project
- [ ] Copy llm_processor_gcp.py to your project
- [ ] Test connection with test_connection()
- [ ] Test with 5-10 sample documents
- [ ] Compare accuracy with old model
- [ ] Update batch_processor.py to use new config
- [ ] Process full dataset
- [ ] Set up stop/start schedule to save costs
- [ ] Configure firewall for your IP only

## 🆘 Getting Help

### View Logs

```bash
# Ollama logs
./deploy_gcp.sh logs

# VM logs
gcloud compute instances get-serial-port-output document-llm-server
```

### SSH Into VM

```bash
./deploy_gcp.sh ssh

# Or manually
gcloud compute ssh document-llm-server --zone=asia-south1-a
```

### Run Diagnostics

```python
from llm_processor_gcp import LLMProcessor

processor = LLMProcessor("qwen2.5:14b", "http://YOUR_VM_IP:11434")
diagnostics = processor.diagnose_connection()
print(diagnostics)
```

## 🎯 Next Steps After Deployment

1. **Benchmark accuracy**: Process 50-100 documents with both models
2. **Measure improvement**: Compare extraction accuracy
3. **Optimize prompts**: Fine-tune document_prompts.py based on results
4. **Scale if needed**: Upgrade to 32b model if 14b isn't accurate enough
5. **Cost optimize**: Set up automated start/stop schedule

## 📞 Quick Command Reference

```bash
# Deploy new VM
./deploy_gcp.sh deploy

# Start stopped VM
./deploy_gcp.sh start

# Stop running VM
./deploy_gcp.sh stop

# Check status
./deploy_gcp.sh status

# SSH into VM
./deploy_gcp.sh ssh

# View logs
./deploy_gcp.sh logs

# Delete VM
./deploy_gcp.sh delete
```

## 🌟 Expected Results

After upgrading from 1.5b to 14b, you should see:

- ✅ Better field extraction accuracy (60-70% → 85-90%)
- ✅ Better handling of Hindi/regional text
- ✅ Better understanding of complex document layouts
- ✅ Fewer manual corrections needed
- ✅ More consistent output format
- ⚠️ Slower processing (10s → 30s per document)
- ⚠️ Monthly cost (~$192 if running 24/7)

The accuracy improvement will save you significant manual review time, making the investment worthwhile!