# Local Testing Guide: Async CPU/GPU Architecture

## ✅ Prerequisites

Make sure you have the following running:

1. **MongoDB** (for job tracking)
```bash
# Option A: Local MongoDB
mongod

# Option B: Docker MongoDB
docker run -d -p 27017:27017 --name mongodb mongo:7.0
```

2. **Ollama** (for LLM inference)
```bash
# Download & install from https://ollama.ai
# Then start Ollama server:
ollama serve

# In another terminal, pull a model:
ollama pull llama2
# OR for faster responses:
ollama pull mistral
```

3. **Python Dependencies**
```bash
cd backend
pip install -r requirements.txt
```

---

## 🚀 Quick Start: 3 Terminals

### Terminal 1: Start MongoDB
```bash
# If using Docker:
docker run -d -p 27017:27017 --name mongodb mongo:7.0

# If using local MongoDB:
mongod
```

### Terminal 2: Start Ollama
```bash
ollama serve
# Should show: "Listening on localhost:11434"
```

### Terminal 3: Start Backend with Inference Worker
```bash
cd backend
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**Expected output:**
```
INFO:     Uvicorn running on http://0.0.0.0:8000
✅ Medical Research Assistant API initialized
✅ Inference worker initialized
🔄 Starting inference worker...
✅ Inference worker task created
✅ Using in-memory async queue (development mode)
```

---

## 📝 Testing the Flow

### Test 1: Health Check
```bash
curl http://localhost:8000/health
```

**Response:**
```json
{
  "status": "healthy",
  "service": "Medical Research Assistant",
  "version": "1.0.0",
  "ollama_model": "mistral",
  "langsmith_enabled": false
}
```

---

### Test 2: Full Async Flow

#### Step 1: Send a query (should return in ~1-2 seconds)
```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What are the latest treatments for type 2 diabetes?",
    "session_id": "test-session-1"
  }' \
  | jq .
```

**Response (fast, ~1.5 sec):**
```json
{
  "query": "What are the latest treatments for type 2 diabetes?",
  "final_report": "📋 Summary generation in progress (Job ID: a1b2c3d4-e5f6-4789-1011-121314151617). Poll /api/inference/a1b2c3d4-e5f6-4789-1011-121314151617 for results.",
  "sources": [
    {
      "pmid": "37648295",
      "title": "Efficacy of SGLT2 inhibitors in type 2 diabetes",
      "authors": ["Smith J", "Johnson M"],
      "published_date": "2024-01",
      "journal": "Diabetes Care",
      "mesh_terms": ["Diabetes Type 2", "Drug Therapy"],
      "relevance_score": 0.95,
      "url": "https://pubmed.ncbi.nlm.nih.gov/37648295",
      "grade": "A (Highly Relevant)"
    },
    ...
  ],
  "reasoning_trace": [
    {
      "node": "retriever",
      "articles_found": 12,
      "query": "What are the latest treatments for type 2 diabetes?"
    },
    {
      "node": "grader",
      "articles_graded": 8,
      "threshold": 0.5,
      "top_3_relevance": [0.95, 0.87, 0.82]
    },
    {
      "node": "summarizer",
      "status": "queued",
      "job_id": "a1b2c3d4-e5f6-4789-1011-121314151617",
      "sources_queued": 8,
      "message": "Job queued to Pub/Sub for GPU inference"
    }
  ],
  "model_used": "mistral",
  "inference_job_id": "a1b2c3d4-e5f6-4789-1011-121314151617"
}
```

**✅ Key Points:**
- ✓ Response in ~1.5 seconds (not waiting for LLM)
- ✓ Sources are already graded and ranked
- ✓ `inference_job_id` provided for polling
- ✓ Status shows job was queued

---

#### Step 2: Poll for job status (watch it progress)

Save the `inference_job_id` from the response above, then poll it:

```bash
# Check status immediately (should be "pending" or "processing")
curl http://localhost:8000/api/inference/a1b2c3d4-e5f6-4789-1011-121314151617 | jq .
```

**Response (still processing):**
```json
{
  "job_id": "a1b2c3d4-e5f6-4789-1011-121314151617",
  "status": "processing",
  "result": null,
  "error": null,
  "created_at": "2024-05-28T12:34:56.789123",
  "started_at": "2024-05-28T12:34:57.123456",
  "completed_at": null
}
```

---

#### Step 3: Wait 5-30 seconds, then poll again

```bash
# Wait a bit (depends on model size and GPU availability)
sleep 10

# Check status again
curl http://localhost:8000/api/inference/a1b2c3d4-e5f6-4789-1011-121314151617 | jq .
```

**Response (completed):**
```json
{
  "job_id": "a1b2c3d4-e5f6-4789-1011-121314151617",
  "status": "completed",
  "result": "## Executive Summary\n\nRecent research highlights several breakthrough treatments for type 2 diabetes...\n\n## Key Findings\n\n- SGLT2 inhibitors show improved glycemic control...\n- GLP-1 agonists demonstrate cardiovascular benefits...\n\n## Clinical Implications\n\n[Full summary with citations...]",
  "error": null,
  "created_at": "2024-05-28T12:34:56.789123",
  "started_at": "2024-05-28T12:34:57.123456",
  "completed_at": "2024-05-28T12:35:22.654321"
}
```

**✅ Timeline Example:**
- 0s: User sends query, gets sources + job_id
- 1.5s: API response (sources ready)
- 1.5-5s: Job status "pending"
- 5-15s: Job status "processing" (LLM working)
- 15-30s: Job status "completed" (summary ready)

---

## 🧪 Advanced Testing

### Test 3: Automated Polling Script

Create `test_polling.py`:

```python
import requests
import time
import json

# Configuration
API_BASE = "http://localhost:8000"
QUERY = "What are treatments for type 2 diabetes?"

# Step 1: Send query
print("📨 Sending query...")
response = requests.post(
    f"{API_BASE}/api/chat",
    json={"query": QUERY, "session_id": "test-1"}
)
result = response.json()
job_id = result["inference_job_id"]
print(f"✅ Response received in {response.elapsed.total_seconds():.2f}s")
print(f"📌 Job ID: {job_id}")
print(f"📊 Found {len(result['sources'])} sources")

# Step 2: Poll until complete
print(f"\n⏳ Polling for job completion...")
start_time = time.time()
while True:
    status_response = requests.get(f"{API_BASE}/api/inference/{job_id}")
    status = status_response.json()
    
    elapsed = time.time() - start_time
    print(f"[{elapsed:.1f}s] Status: {status['status']}", end="\r")
    
    if status["status"] == "completed":
        print(f"\n✅ Completed in {elapsed:.1f}s!")
        print(f"\n📋 Summary (first 500 chars):\n{status['result'][:500]}...\n")
        break
    elif status["status"] == "failed":
        print(f"\n❌ Job failed: {status['error']}")
        break
    
    time.sleep(2)  # Poll every 2 seconds
```

**Run it:**
```bash
python test_polling.py
```

---

### Test 4: Concurrent Requests

Create `test_concurrent.py`:

```python
import requests
import time
from concurrent.futures import ThreadPoolExecutor
import json

API_BASE = "http://localhost:8000"
QUERIES = [
    "What are treatments for diabetes?",
    "Latest research on hypertension?",
    "Cancer treatment advances?",
    "COVID-19 vaccine effectiveness?"
]

def send_query(query):
    """Send a single query and track job."""
    try:
        response = requests.post(
            f"{API_BASE}/api/chat",
            json={"query": query}
        )
        result = response.json()
        return {
            "query": query,
            "job_id": result["inference_job_id"],
            "response_time": response.elapsed.total_seconds(),
            "sources_count": len(result["sources"])
        }
    except Exception as e:
        return {"query": query, "error": str(e)}

# Send 4 queries concurrently
print("🚀 Sending 4 concurrent queries...")
start = time.time()

with ThreadPoolExecutor(max_workers=4) as executor:
    results = list(executor.map(send_query, QUERIES))

print(f"✅ All queries sent in {time.time() - start:.2f}s\n")

# Display results
for i, result in enumerate(results, 1):
    if "error" not in result or result["error"] is None:
        print(f"{i}. Query: {result['query'][:50]}...")
        print(f"   Response time: {result['response_time']:.2f}s")
        print(f"   Sources found: {result['sources_count']}")
        print(f"   Job ID: {result['job_id']}")
    else:
        print(f"{i}. Query: {result['query'][:50]}... ERROR: {result['error']}")
    print()

# Now show that jobs are processing in parallel
print("💾 Jobs are now processing in parallel on the worker!")
print("📊 Check MongoDB: db.inference_jobs.find()")
```

**Run it:**
```bash
python test_concurrent.py
```

---

### Test 5: Check MongoDB Job Store

```bash
# Connect to MongoDB
mongosh

# In MongoDB shell:
use medical_research
db.inference_jobs.find().pretty()

# Or filter by status:
db.inference_jobs.find({status: "completed"}).pretty()
db.inference_jobs.find({status: "processing"}).pretty()
db.inference_jobs.find({status: "pending"}).pretty()
```

---

## 🔍 Debugging & Monitoring

### Check Backend Logs

Look for these log patterns in the backend terminal:

**Successful query:**
```
📨 Received query: What are treatments for diabetes?
🚀 Executing research workflow...
🔍 RETRIEVER NODE: Fetching medical abstracts from PubMed...
✅ Retrieved 12 articles
📊 GRADER NODE: Filtering and ranking articles by relevance...
✅ Graded 8 articles
📝 SUMMARIZER NODE: Queuing medical report for GPU inference...
✅ Job a1b2c3d4... queued for GPU inference
```

**Worker processing job:**
```
📨 Processing job a1b2c3d4-e5f6-4789-1011-121314151617 from queue
⚙️  Processing job a1b2c3d4-e5f6-4789-1011-121314151617...
🤖 Invoking Ollama (mistral) for GPU inference...
✅ Summary generated (3500 chars)
✅ Job a1b2c3d4-e5f6-4789-1011-121314151617 completed successfully
```

---

### Monitor Queue Depth

In the backend terminal, you'll see:
```
✅ Job a1b2c3d4... queued (queue size: 1)
```

This shows:
- 1 = current job just queued
- 2+ = multiple jobs waiting (worker will process them sequentially)

---

## ⏱️ Performance Metrics to Watch

| Metric | Expected | Notes |
|--------|----------|-------|
| **API response time** | 1-2 sec | Retrieval + grading only |
| **Job queued latency** | <0.1 sec | From summarizer to queue |
| **LLM inference time** | 5-30 sec | Depends on model & source count |
| **Polling roundtrip** | <0.1 sec | MongoDB query |
| **Concurrent job handling** | All queued | Worker processes sequentially |

---

## 🛠️ Troubleshooting

### Issue: "Connection refused" to MongoDB
```
❌ MongoDB connection failed
```
**Solution:**
```bash
# Start MongoDB
docker run -d -p 27017:27017 mongo:7.0
# OR
mongod
```

---

### Issue: "Connection refused" to Ollama
```
❌ Cannot connect to Ollama at http://localhost:11434
```
**Solution:**
```bash
# Start Ollama
ollama serve

# Pull model (if not already done)
ollama pull mistral
```

---

### Issue: Worker not processing jobs
```
⚠️  In-memory async queue (development mode)
✅ Inference worker initialized
```

But jobs stuck in "pending":

**Solution:**
Check that the worker is running by looking for this in logs:
```
🔄 Starting inference worker...
✅ Inference worker task created
```

If not seen, restart the backend.

---

### Issue: Jobs fail with "Ollama error"
```
❌ Job failed: Ollama connection refused
```

**Solution:**
1. Verify Ollama is running: `curl http://localhost:11434/api/tags`
2. Verify model exists: `ollama list`
3. Pull model if missing: `ollama pull mistral`

---

## 📊 Expected Output Timeline

### Scenario: User asks "What are treatments for diabetes?"

**Terminal 1 (MongoDB)** - just runs silently in background

**Terminal 2 (Ollama)** - shows model loading:
```
[GIN] GET /api/tags -> status 200
```

**Terminal 3 (Backend)** - detailed flow:
```
Time 0s:
📨 Received query: What are treatments for diabetes?
🚀 Executing research workflow...

Time 0.2s:
🔍 RETRIEVER NODE: Fetching medical abstracts from PubMed...
✅ Retrieved 12 articles

Time 0.8s:
📊 GRADER NODE: Filtering and ranking articles...
✅ Graded 8 articles
📝 SUMMARIZER NODE: Queuing medical report...
✅ Job a1b2c3d4-e5f6... queued for GPU inference (queue size: 1)
✅ Chat response prepared: 8 sources cited

Time 1.5s (API response goes to client) ✓

Time 1.5-2s:
📨 Processing job a1b2c3d4-e5f6... from queue
⚙️  Processing job...
🤖 Invoking Ollama for GPU inference...

Time 5-30s (LLM generating summary):
[GPU/CPU working...]

Time 20s (example):
✅ Summary generated (3500 chars)
✅ Job completed successfully

Client polls and gets status="completed" ✓
```

---

## ✅ Success Checklist

- [ ] MongoDB running (docker or local)
- [ ] Ollama server running
- [ ] Model pulled (`ollama list` shows model)
- [ ] Backend started (`python -m uvicorn main:app --reload`)
- [ ] Worker initialized (see log: "Inference worker task created")
- [ ] Health check returns 200 (`curl http://localhost:8000/health`)
- [ ] Query returns with `inference_job_id` in ~1.5 sec
- [ ] Polling shows job status progression (pending → processing → completed)
- [ ] Final result includes summary text

---

## 🎯 What This Proves

✅ **CPU/GPU Separation Works:**
- Retrieval/grading happen immediately on CPU
- User gets fast response with sources

✅ **Non-Blocking Architecture:**
- LLM inference happens in background
- Multiple requests can queue without blocking

✅ **Cloud-Ready:**
- Job tracking in MongoDB (production-ready)
- In-memory queue works locally (auto-switches to Pub/Sub in cloud)
- Async/await throughout (GKE compatible)

✅ **Ready for Production:**
- Error handling (job failures logged)
- Status tracking (polling endpoint)
- Scalable (worker can run in separate pod)

---

## Next Steps

After local testing works:

1. **Frontend Integration** → Update React to poll for results
2. **Docker Compose** → Test with `docker-compose up`
3. **Kubernetes** → Deploy to GKE with GPU node pool
