"""
Test Connection to GCP Ollama Server
Verifies that your local machine can connect to the GCP VM
"""

import sys
import os
import requests
import json
from pathlib import Path

# Try to load from .env
try:
    from dotenv import load_dotenv
    load_dotenv()
    print("✓ Loaded .env file")
except ImportError:
    print("⚠️  python-dotenv not installed")
    print("   Install: pip install python-dotenv")

# Load configuration
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
LLM_MODEL = os.getenv("LLM_MODEL", "qwen2.5:32b")

print("=" * 70)
print("GCP OLLAMA CONNECTION TEST")
print("=" * 70)
print(f"\nConfiguration:")
print(f"  Ollama URL: {OLLAMA_URL}")
print(f"  Model: {LLM_MODEL}")
print("")

# Test 1: Check if Ollama is reachable
print("Test 1: Checking Ollama server...")
try:
    response = requests.get(f"{OLLAMA_URL}/api/tags", timeout=5)
    
    if response.status_code == 200:
        print("✓ Ollama server is reachable!")
        
        # Parse available models
        data = response.json()
        models = data.get('models', [])
        
        if models:
            print(f"\nAvailable models ({len(models)}):")
            for model in models:
                name = model.get('name', 'unknown')
                size_gb = model.get('size', 0) / (1024**3)
                modified = model.get('modified_at', 'unknown')
                
                if name == LLM_MODEL:
                    print(f"  ✓ {name} ({size_gb:.1f} GB) - CONFIGURED MODEL")
                else:
                    print(f"    {name} ({size_gb:.1f} GB)")
        else:
            print("⚠️  No models found on server")
            
    else:
        print(f"✗ Server returned status code: {response.status_code}")
        sys.exit(1)
        
except requests.exceptions.Timeout:
    print("✗ Connection timeout!")
    print("\nTroubleshooting:")
    print("  1. Check if VM is running:")
    print("     gcloud compute instances list")
    print("  2. Verify static IP in .env matches VM IP")
    print("  3. Check firewall allows your IP")
    sys.exit(1)
    
except requests.exceptions.ConnectionError as e:
    print(f"✗ Connection failed: {e}")
    print("\nTroubleshooting:")
    print("  1. Is the VM running?")
    print("  2. Is your IP whitelisted in firewall?")
    print("  3. Is the URL correct in .env?")
    sys.exit(1)

except Exception as e:
    print(f"✗ Unexpected error: {e}")
    sys.exit(1)

# Test 2: Check if configured model is available
print(f"\nTest 2: Checking if {LLM_MODEL} is available...")
if any(m.get('name') == LLM_MODEL for m in models):
    print(f"✓ Model {LLM_MODEL} is available!")
else:
    print(f"✗ Model {LLM_MODEL} NOT found")
    print("\nTo install the model, SSH into VM and run:")
    print(f"  ollama pull {LLM_MODEL}")
    sys.exit(1)

# Test 3: Try a simple inference
print(f"\nTest 3: Testing inference with {LLM_MODEL}...")
print("Sending test prompt (this may take 30-60 seconds)...")

test_prompt = """Extract the name from this text:
Name: Dr. Rajesh Kumar
Registration: 12345
"""

payload = {
    "model": LLM_MODEL,
    "prompt": test_prompt,
    "stream": False,
    "options": {
        "temperature": 0.1,
        "num_predict": 100
    }
}

try:
    response = requests.post(
        f"{OLLAMA_URL}/api/generate",
        json=payload,
        timeout=120  # 2 minute timeout for 32b model
    )
    
    if response.status_code == 200:
        result = response.json()
        llm_response = result.get('response', '')
        
        print("✓ Inference successful!")
        print(f"\nLLM Response:")
        print("-" * 50)
        print(llm_response[:200])  # First 200 chars
        print("-" * 50)
        
        # Performance metrics
        eval_count = result.get('eval_count', 0)
        eval_duration = result.get('eval_duration', 0) / 1e9  # ns to seconds
        
        if eval_count > 0 and eval_duration > 0:
            tokens_per_sec = eval_count / eval_duration
            print(f"\nPerformance:")
            print(f"  Tokens generated: {eval_count}")
            print(f"  Duration: {eval_duration:.1f} seconds")
            print(f"  Speed: {tokens_per_sec:.1f} tokens/second")
            
            if tokens_per_sec < 5:
                print("\n⚠️  Warning: Very slow inference speed")
                print("   This is normal for 32b model on CPU")
                print("   Expected: 5-15 tokens/second on n1-highmem-8")
    else:
        print(f"✗ Inference failed: {response.status_code}")
        print(response.text)
        sys.exit(1)
        
except requests.exceptions.Timeout:
    print("✗ Inference timed out")
    print("   The 32b model is very slow, this might take 2-3 minutes")
    print("   Try increasing timeout or use smaller model for testing")
    sys.exit(1)
    
except Exception as e:
    print(f"✗ Inference error: {e}")
    sys.exit(1)

# Final summary
print("\n" + "=" * 70)
print("🎉 ALL TESTS PASSED!")
print("=" * 70)
print("\nYour GCP Ollama setup is working correctly!")
print("")
print("Next steps:")
print("  1. Run batch processing: python batch_processor.py /path/to/docs")
print("  2. Monitor costs: gcloud billing accounts list")
print("  3. Stop VM when done: ./deploy_gcp_static.sh stop")
print("")
print("=" * 70)