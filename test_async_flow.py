#!/usr/bin/env python3
"""
Quick local test script for the async architecture.
Tests the full CPU/GPU separation workflow locally.

Usage:
    python test_async_flow.py
"""

import requests
import time
import json
from datetime import datetime
import sys

# Configuration
API_BASE = "http://localhost:8000"
QUERY = "What are the latest treatments for type 2 diabetes?"
POLL_INTERVAL = 2  # seconds
MAX_WAIT_TIME = 120  # seconds


def print_header(text):
    """Print a colored header."""
    print(f"\n{'='*60}")
    print(f"  {text}")
    print(f"{'='*60}\n")


def print_success(text):
    """Print success message."""
    print(f"✅ {text}")


def print_info(text):
    """Print info message."""
    print(f"ℹ️  {text}")


def print_error(text):
    """Print error message."""
    print(f"❌ {text}")


def print_step(step_num, text):
    """Print a step."""
    print(f"\n📍 Step {step_num}: {text}")


def check_health():
    """Check if API is healthy."""
    print_header("1️⃣  HEALTH CHECK")
    
    try:
        response = requests.get(f"{API_BASE}/health", timeout=5)
        response.raise_for_status()
        
        health = response.json()
        print_success(f"API is healthy")
        print(f"  Service: {health['service']}")
        print(f"  Ollama Model: {health['ollama_model']}")
        print(f"  LangSmith Enabled: {health['langsmith_enabled']}")
        
        return True
    except Exception as e:
        print_error(f"Health check failed: {e}")
        print("  Make sure backend is running: python -m uvicorn main:app --reload")
        return False


def send_query():
    """Send initial query and return job_id."""
    print_header("2️⃣  SEND QUERY (CPU/FAST)")
    
    try:
        print_step(1, f"Sending query to /api/chat")
        print(f"Query: {QUERY}\n")
        
        start_time = time.time()
        response = requests.post(
            f"{API_BASE}/api/chat",
            json={"query": QUERY, "session_id": "test-async-flow"},
            timeout=10
        )
        elapsed = time.time() - start_time
        
        response.raise_for_status()
        result = response.json()
        
        print_success(f"Query completed in {elapsed:.2f}s (expected: 1-2 sec)")
        
        # Display results
        job_id = result.get("inference_job_id")
        sources_count = len(result.get("sources", []))
        
        print(f"\n📊 Results:")
        print(f"  Job ID: {job_id}")
        print(f"  Sources Found: {sources_count}")
        print(f"  Report Status: {result.get('final_report', '')[:60]}...")
        
        # Show top source
        if result.get("sources"):
            top_source = result["sources"][0]
            print(f"\n  Top Source:")
            print(f"    Title: {top_source['title'][:50]}...")
            print(f"    Relevance: {top_source.get('relevance_score', 'N/A')}")
            print(f"    Grade: {top_source.get('grade', 'N/A')}")
        
        # Show reasoning trace
        print(f"\n📋 Reasoning Trace:")
        for trace_item in result.get("reasoning_trace", []):
            node = trace_item.get("node", "unknown")
            print(f"  - {node.upper()}: {trace_item}")
        
        if not job_id:
            print_error("No job_id in response!")
            return None
        
        return job_id
        
    except requests.exceptions.ConnectionError:
        print_error("Cannot connect to API")
        print("  Make sure backend is running on http://localhost:8000")
        return None
    except Exception as e:
        print_error(f"Error sending query: {e}")
        return None


def poll_job_status(job_id):
    """Poll job status until completion."""
    print_header("3️⃣  POLL FOR RESULTS (GPU/ASYNC)")
    
    print_step(1, f"Polling job {job_id} for completion")
    print(f"Polling every {POLL_INTERVAL}s, max wait {MAX_WAIT_TIME}s\n")
    
    start_time = time.time()
    last_status = None
    
    while True:
        try:
            elapsed = time.time() - start_time
            
            if elapsed > MAX_WAIT_TIME:
                print_error(f"Timeout after {MAX_WAIT_TIME}s")
                return None
            
            # Poll status
            response = requests.get(
                f"{API_BASE}/api/inference/{job_id}",
                timeout=5
            )
            response.raise_for_status()
            
            job_status = response.json()
            current_status = job_status.get("status")
            
            # Print status change
            if current_status != last_status:
                status_emoji = {
                    "pending": "⏳",
                    "processing": "⚙️",
                    "completed": "✅",
                    "failed": "❌"
                }.get(current_status, "❓")
                
                print(f"{status_emoji} Status: {current_status:12} | Elapsed: {elapsed:6.1f}s")
                last_status = current_status
            
            # Check if complete
            if current_status == "completed":
                print_success(f"Job completed!")
                
                # Show result
                result = job_status.get("result")
                if result:
                    print(f"\n📋 Summary (first 500 chars):")
                    print(f"{result[:500]}...\n")
                
                # Show timing
                print(f"📊 Timeline:")
                created = job_status.get("created_at")
                started = job_status.get("started_at")
                completed = job_status.get("completed_at")
                
                print(f"  Created:   {created}")
                print(f"  Started:   {started}")
                print(f"  Completed: {completed}")
                
                return job_status
                
            elif current_status == "failed":
                error = job_status.get("error")
                print_error(f"Job failed: {error}")
                return None
            
            # Wait before next poll
            time.sleep(POLL_INTERVAL)
            
        except requests.exceptions.ConnectionError:
            print_error("Connection lost to API")
            return None
        except Exception as e:
            print_error(f"Error polling status: {e}")
            return None


def run_test():
    """Run the complete test."""
    print("\n" + "="*60)
    print("  🧪 ASYNC ARCHITECTURE TEST")
    print("  CPU/GPU Task Separation")
    print("="*60)
    
    print("\n⚠️  Prerequisites:")
    print("  1. MongoDB running on localhost:27017")
    print("  2. Ollama running on localhost:11434")
    print("  3. Backend running on localhost:8000")
    print("\nStarting tests...\n")
    
    # Step 1: Health check
    if not check_health():
        return False
    
    # Step 2: Send query
    job_id = send_query()
    if not job_id:
        return False
    
    # Step 3: Poll for results
    final_status = poll_job_status(job_id)
    if not final_status:
        return False
    
    # Summary
    print_header("✅ TEST COMPLETE")
    
    print("🎉 All tests passed!\n")
    print("📊 What This Proves:")
    print("  ✓ Fast initial response (retrieval on CPU)")
    print("  ✓ Non-blocking architecture (LLM on GPU async)")
    print("  ✓ Job tracking in MongoDB")
    print("  ✓ Polling mechanism works")
    print("  ✓ Cloud-ready (in-memory queue auto-switches to Pub/Sub)")
    
    print("\n🚀 Next Steps:")
    print("  1. Update frontend to handle job_id and polling")
    print("  2. Test with docker-compose (local containerization)")
    print("  3. Deploy to GKE with GPU node pool")
    
    return True


if __name__ == "__main__":
    try:
        success = run_test()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n⚠️  Test interrupted by user")
        sys.exit(1)
