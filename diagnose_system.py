#!/usr/bin/env python3
"""
Diagnostic script to test each component.
Helps identify which part is timing out.
"""

import requests
import time

API_BASE = "http://localhost:8000"

print("\n" + "="*60)
print("  🔍 DIAGNOSTIC TEST")
print("="*60)

# Test 1: Health
print("\n1️⃣  Health Check...")
try:
    r = requests.get(f"{API_BASE}/health", timeout=5)
    if r.status_code == 200:
        print("   ✅ API healthy")
    else:
        print("   ❌ API error")
except Exception as e:
    print(f"   ❌ Error: {e}")

# Test 2: Ollama
print("\n2️⃣  Ollama Check...")
try:
    r = requests.get("http://localhost:11434/api/tags", timeout=5)
    if r.status_code == 200:
        models = r.json().get("models", [])
        print(f"   ✅ Ollama running ({len(models)} models)")
    else:
        print("   ❌ Ollama error")
except Exception as e:
    print(f"   ❌ Error: {e}")

# Test 3: Ollama Inference (slow!)
print("\n3️⃣  Ollama Inference (this takes 10-30 seconds)...")
try:
    print("   ⏳ Running inference...")
    start = time.time()
    r = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model": "mistral",
            "prompt": "What is diabetes?",
            "stream": False
        },
        timeout=60
    )
    elapsed = time.time() - start
    if r.status_code == 200:
        print(f"   ✅ Inference works ({elapsed:.1f}s)")
    else:
        print(f"   ❌ Error: {r.status_code}")
except Exception as e:
    print(f"   ❌ Error: {e}")

# Test 4: Chat Endpoint (long timeout)
print("\n4️⃣  Chat Endpoint (this takes 15-30 seconds)...")
try:
    print("   ⏳ Sending query...")
    start = time.time()
    r = requests.post(
        f"{API_BASE}/api/chat",
        json={"query": "What is diabetes?", "session_id": "test"},
        timeout=60
    )
    elapsed = time.time() - start
    if r.status_code == 200:
        data = r.json()
        print(f"   ✅ Chat works ({elapsed:.1f}s)")
        print(f"   📊 Sources: {len(data.get('sources', []))}")
        print(f"   🔑 Job ID: {data.get('inference_job_id')}")
    else:
        print(f"   ❌ Error: {r.status_code}")
        print(f"   Response: {r.text[:200]}")
except requests.exceptions.Timeout:
    print(f"   ❌ TIMED OUT after 60 seconds")
    print("   Backend is not responding - check backend logs!")
except Exception as e:
    print(f"   ❌ Error: {e}")

print("\n" + "="*60)
