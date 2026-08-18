# 🚀 Local Testing Quick Start

## Option A: Manual Testing (3 Terminals) - ⭐ Recommended for First Test

### Requirements
- Python 3.9+
- MongoDB installed or Docker
- Ollama installed or Docker
- curl or Postman

### Step 1: Start MongoDB
```bash
# Using Docker (simplest)
docker run -d -p 27017:27017 --name mongodb mongo:7.0

# OR using local MongoDB
mongod
```

### Step 2: Start Ollama
```bash
# Terminal 2
ollama serve

# In another terminal, pull the model (once):
ollama pull mistral
```

### Step 3: Start Backend with Worker
```bash
# Terminal 3
cd backend
pip install -r requirements.txt
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**Expected output:**
```
✅ Medical Research Assistant API initialized
✅ Inference worker initialized
🔄 Starting inference worker...
✅ Inference worker task created
✅ Using in-memory async queue (development mode)
```

### Step 4: Test the Flow (Terminal 4)
```bash
# Send a query
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"query": "What are treatments for diabetes?"}' \
  | jq .

# Save the inference_job_id from response, then poll:
curl http://localhost:8000/api/inference/{job_id} | jq .

# Check status again after a few seconds:
curl http://localhost:8000/api/inference/{job_id} | jq .status
```

---

## Option B: Automated Testing (Python Script)

### Quick Test
```bash
cd ..  # Go to med-research-assistant directory
pip install requests
python test_async_flow.py
```

**This tests:**
- ✓ Health check
- ✓ Query submission (fast response)
- ✓ Job polling (async processing)
- ✓ Result retrieval
- ✓ Performance metrics

---

## Option C: Docker Compose (One Command)

### Prerequisites
- Docker installed
- Docker Compose installed

### Step 1: Start All Services
```bash
# From med-research-assistant root directory
docker-compose up -d

# Watch logs
docker-compose logs -f backend
```

### Step 2: Wait for Services to Be Ready
```bash
# Check health
curl http://localhost:8000/health

# Should return:
# {
#   "status": "healthy",
#   "service": "Medical Research Assistant",
#   ...
# }
```

### Step 3: Run Tests
```bash
python test_async_flow.py
```

### Cleanup
```bash
docker-compose down
```

---

## Expected Test Results

### Timeline
```
0.0s   → Send POST /api/chat
        → FastAPI processes: Retrieve → Grade (CPU)
1.5s   ← Get response with job_id + sources (✓ FAST)
        → Background worker starts LLM inference on GPU
1.5-5s → Poll /api/inference/{job_id}
        → Status: "processing"
5-30s  → Worker runs Ollama LLM (depends on model)
30s    → Poll again
        → Status: "completed"
        → Result: Full medical summary (✓ READY)
```

### Metrics to Verify
| Metric | Expected | What It Proves |
|--------|----------|----------------|
| API response | 1-2 sec | CPU-only path (retrieval + grading) |
| Job status pending | <0.1 sec | Queue latency |
| LLM inference | 5-30 sec | GPU processing in background |
| Polling latency | <0.1 sec | MongoDB query speed |
| Concurrent jobs | All queue | Non-blocking architecture |

---

## Monitoring

### Backend Logs
Watch for these patterns:

**Successful query:**
```
📨 Received query: ...
✅ Retrieved 8 articles
✅ Graded 6 articles  
✅ Job {uuid} queued for GPU inference
```

**Worker processing:**
```
📨 Processing job {uuid} from queue
🤖 Invoking Ollama (mistral) for GPU inference...
✅ Job {uuid} completed successfully
```

### MongoDB Monitoring
```bash
# Connect to MongoDB
mongosh

# Check job collection
use medical_research
db.inference_jobs.find().pretty()

# Filter by status
db.inference_jobs.find({status: "completed"}).pretty()
```

---

## Troubleshooting

### Backend won't start: "ModuleNotFoundError"
```bash
cd backend
pip install -r requirements.txt
```

### Connection refused to MongoDB
```bash
# Check if running
docker ps | grep mongodb

# Or start it
docker run -d -p 27017:27017 mongo:7.0
```

### Connection refused to Ollama
```bash
# Check if running
curl http://localhost:11434/api/tags

# Or start it
ollama serve
```

### Job stuck in "pending"
- Verify worker is running in backend terminal
- Check worker logs for errors
- Restart backend: `Ctrl+C` then run again

### Ollama model not found
```bash
# Pull the model
ollama pull mistral

# Verify it's installed
ollama list
```

---

## Performance Tips

### For Faster Testing
Use a smaller/faster model:
```bash
# Faster responses (~5-10s per query)
ollama pull neural-chat

# Slowest but best quality (~30-60s per query)
ollama pull llama2
```

### GPU Support
If you have NVIDIA GPU:

**Update docker-compose.yml:**
```yaml
ollama:
  deploy:
    resources:
      reservations:
        devices:
          - driver: nvidia
            count: 1
            capabilities: [gpu]
  environment:
    OLLAMA_NUM_GPU: 1
```

**Then restart:**
```bash
docker-compose down
docker-compose up -d
```

---

## Testing Concurrent Requests

Create `test_concurrent.py`:
```python
import requests
import concurrent.futures
import time

API = "http://localhost:8000/api/chat"
QUERIES = [
    "What are treatments for diabetes?",
    "Latest cancer research?",
    "COVID-19 vaccine effectiveness?",
    "Hypertension treatment advances?"
]

def send_query(q):
    r = requests.post(API, json={"query": q})
    return r.json()

print("Sending 4 concurrent queries...")
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as e:
    results = list(e.map(send_query, QUERIES))

print(f"✅ All queries sent in parallel!")
for i, r in enumerate(results, 1):
    print(f"  {i}. Job ID: {r['inference_job_id']}")
    print(f"     Sources: {len(r['sources'])}")
```

**Run it:**
```bash
python test_concurrent.py
```

This proves multiple requests queue independently (non-blocking).

---

## ✅ Success Criteria

- [ ] Backend health check returns 200
- [ ] Query returns in <2 seconds with job_id
- [ ] Sources are ranked and graded
- [ ] Polling shows job progression: pending → processing → completed
- [ ] Final result contains medical summary
- [ ] MongoDB stores all jobs
- [ ] Multiple concurrent requests queue without blocking

---

## Next Steps

After local testing works:

1. **Frontend Integration**
   - Update React to poll for job_id results
   - Show "Generating summary..." UI
   - Display final summary when ready

2. **Docker Testing**
   - Test with `docker-compose up`
   - Verify all services communicate correctly

3. **Cloud Deployment**
   - Deploy to GKE
   - Set up GPU node pool
   - Configure Google Cloud Pub/Sub

---

## Questions?

Check logs:
- Backend: Terminal with `uvicorn` running
- Worker: Same terminal as backend (logs include "Processing job")
- MongoDB: `docker logs mongodb`
- Ollama: Terminal with `ollama serve`

Good luck! 🚀
