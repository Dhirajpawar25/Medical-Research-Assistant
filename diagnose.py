#!/usr/bin/env python3
"""
Quick diagnostic script to check all services and find bottlenecks.
"""

import socket
import time
import sys

def check_port(host, port, name):
    """Check if a service is listening on a port."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        result = sock.connect_ex((host, port))
        sock.close()
        
        if result == 0:
            print(f"✅ {name:20} - OK ({host}:{port})")
            return True
        else:
            print(f"❌ {name:20} - NOT RUNNING ({host}:{port})")
            return False
    except Exception as e:
        print(f"❌ {name:20} - ERROR: {e}")
        return False

def test_http(url, name, timeout=5):
    """Test if HTTP endpoint responds."""
    try:
        import requests
        start = time.time()
        response = requests.get(url, timeout=timeout)
        elapsed = time.time() - start
        
        if response.status_code == 200:
            print(f"✅ {name:20} - OK ({elapsed:.2f}s)")
            return True
        else:
            print(f"⚠️  {name:20} - HTTP {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ {name:20} - ERROR: {e}")
        return False

print("\n" + "="*60)
print("  🔍 DIAGNOSTIC CHECK")
print("="*60 + "\n")

print("📍 Step 1: Network Connectivity\n")
check_port('localhost', 27017, 'MongoDB')
check_port('localhost', 11434, 'Ollama')
check_port('localhost', 8000, 'Backend')

print("\n📍 Step 2: HTTP Endpoints\n")
test_http('http://localhost:8000/health', 'Backend Health', timeout=10)
test_http('http://localhost:11434/api/tags', 'Ollama Tags', timeout=10)

print("\n📍 Step 3: Backend Chat Endpoint\n")
print("⏳ Testing /api/chat (this may take 30-60 seconds)...\n")

try:
    import requests
    import json
    
    start = time.time()
    response = requests.post(
        'http://localhost:8000/api/chat',
        json={'query': 'What is diabetes?', 'session_id': 'test'},
        timeout=120
    )
    elapsed = time.time() - start
    
    if response.status_code == 200:
        data = response.json()
        job_id = data.get('inference_job_id')
        sources = len(data.get('sources', []))
        
        print(f"✅ Chat endpoint responded in {elapsed:.2f}s")
        print(f"   Job ID: {job_id}")
        print(f"   Sources: {sources}")
        print(f"   Status: {data.get('final_report', 'N/A')[:80]}")
    else:
        print(f"❌ Chat endpoint returned {response.status_code}")
        print(f"   Response: {response.text[:200]}")
        
except Exception as e:
    print(f"❌ Chat endpoint error: {e}")

print("\n" + "="*60)
print("  END DIAGNOSTICS")
print("="*60 + "\n")
