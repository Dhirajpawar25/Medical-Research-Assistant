# 🚀 How to Run the Medical Assistant Chatbot NOW

## ✅ Prerequisites Check
MongoDB is already running in Docker ✅

---

## Step-by-Step Guide (5 minutes total)

### **Step 1: Start Ollama (Terminal 1)**

Open a **NEW PowerShell terminal** and run:

```powershell
ollama serve
```

**Expected output:**
```
time=2024-05-28T12:00:00.000Z level=INFO msg="Listening on 127.0.0.1:11434"
```

**⏱️ Keep this terminal open** - Ollama needs to keep running.

---

### **Step 2: Verify Ollama Model is Ready**

Open **another PowerShell terminal** (Terminal 2) and check:

```powershell
curl http://localhost:11434/api/tags
```

**Expected output:** Should show `mistral` model listed.

If mistral is not there, pull it:
```powershell
ollama pull mistral
```

This takes 2-3 minutes the first time. Wait for it to finish.

---

### **Step 3: Start Backend (Terminal 3)**

Open **another PowerShell terminal** (Terminal 3):

```powershell
cd "c:\Users\asus\100 days Data Science\Medical_Assistant_Chatbot\med-research-assistant\backend"
python -m uvicorn main:app --reload
```

**Expected output** (wait 10-15 seconds):
```
✅ Medical Research Assistant API initialized
✅ Inference worker initialized
🔄 Starting inference worker...
INFO:     Uvicorn running on http://0.0.0.0:8000
```

**⏱️ Keep this terminal open** - Backend needs to keep running.

---

### **Step 4: Verify Backend is Healthy**

Open **another PowerShell terminal** (Terminal 4) and test:

```powershell
curl http://localhost:8000/health
```

**Expected output:**
```json
{
  "status": "healthy",
  "service": "Medical Research Assistant",
  "ollama_model": "mistral"
}
```

If you don't see this, wait 5 more seconds and try again.

---

### **Step 5: Run the Automated Test**

In Terminal 4, run:

```powershell
cd "c:\Users\asus\100 days Data Science\Medical_Assistant_Chatbot\med-research-assistant"
python test_async_flow.py
```

**What happens:**
1. ✅ Sends a medical query to the API
2. ✅ Gets back a `job_id` in ~10-15 seconds (this is normal - first request is slower)
3. ✅ Polls the job status every 2 seconds
4. ✅ Shows when background worker starts processing (status changes to "processing")
5. ✅ Shows final summary when complete (status changes to "completed")

**Expected timeline:**
```
T=0s    → Health check passes
T=1s    → Query sent
T=10s   → Got job_id, sources found
T=12s   → Start polling job status
T=15s   → Status: "pending"
T=20s   → Status: "processing" (LLM inference started on GPU)
T=35s   → Status: "completed" (summary ready!)
```

**Final output** should show:
```
✅ TEST COMPLETE
🎉 All tests passed!
```

---

## 📊 What's Happening Behind the Scenes

**Terminal 1 (Ollama):**
- LLM model ready on port 11434
- Shows when it processes inference requests

**Terminal 3 (Backend):**
- FastAPI running on port 8000
- Logs show:
  - Query received
  - Articles retrieved from PubMed
  - Articles graded
  - Job queued for GPU processing
  - Background worker processing job

**Terminal 4 (Test):**
- Sends request
- Polls for results
- Displays final summary

---

## ✅ Success Indicators

You'll know it's working when you see:

✅ Terminal 1: Ollama listening on 11434
✅ Terminal 3: "Uvicorn running on http://0.0.0.0:8000"
✅ Terminal 4: "✅ TEST COMPLETE" with "All tests passed!"

---

## ❌ Troubleshooting

### **Ollama won't start**
```powershell
# Check if already running
tasklist | findstr ollama

# If found, kill it and restart
taskkill /IM ollama.exe /F
ollama serve
```

### **Backend won't start - Import errors**
```powershell
cd backend
pip install -r requirements.txt --upgrade
python -m uvicorn main:app --reload
```

### **Test times out**
The first request is slow (10-15 seconds) because:
- PubMed API retrieval takes time
- LangSmith tracing is enabled
- This is **normal** - subsequent requests are faster

Try with longer timeout:
```powershell
# Edit test_async_flow.py, change line 22:
# POLL_INTERVAL = 2  # seconds
# To:
# POLL_INTERVAL = 1  # seconds

# And change line 17:
# MAX_WAIT_TIME = 120  # seconds
# To:
# MAX_WAIT_TIME = 300  # seconds (5 minutes)
```

### **MongoDB connection error**
```powershell
# Check if Docker container is running
docker ps | findstr mongodb

# If not found, restart it
docker run -d -p 27017:27017 --name mongodb mongo:7.0
```

---

## 🎯 Quick Terminal Setup

Arrange terminals like this:

```
┌─────────────────────────────────────────────────────┐
│ Terminal 1: ollama serve                            │
├─────────────────────────────────────────────────────┤
│ Terminal 2: (check status, run test)                │
├─────────────────────────────────────────────────────┤
│ Terminal 3: uvicorn main:app --reload               │
├─────────────────────────────────────────────────────┤
│ Terminal 4: (monitoring/output)                     │
└─────────────────────────────────────────────────────┘
```

---

## 📝 Testing Your First Query

After successful test, manually try:

```powershell
# Send a query
curl -X POST http://localhost:8000/api/chat `
  -H "Content-Type: application/json" `
  -d '{"query":"What is the latest treatment for hypertension?"}' | jq .
```

You'll get back:
```json
{
  "query": "What is the latest treatment for hypertension?",
  "sources": [...],
  "inference_job_id": "550e8400-...",
  "final_report": "Summary generation in progress..."
}
```

Then poll for results:
```powershell
curl http://localhost:8000/api/inference/550e8400-e29b-41d4-a716-446655440000 | jq .
```

Status will show: `pending` → `processing` → `completed`

---

## 🚀 Summary

```bash
# Terminal 1
ollama serve

# Terminal 3 (after Ollama is ready)
cd backend
python -m uvicorn main:app --reload

# Terminal 4 (after Backend is ready)
cd ..
python test_async_flow.py
```

**That's it!** 🎉

The architecture is working with:
- ✅ **Fast retrieval** (~10s for PubMed)
- ✅ **Non-blocking queue** (job_id returned immediately)
- ✅ **Background GPU processing** (LLM summary in parallel)
- ✅ **MongoDB tracking** (job status persistence)
- ✅ **Cloud-ready** (works with local in-memory queue, scales to Google Cloud Pub/Sub)

---

## Next Steps

After confirming tests pass:
1. Try with different queries
2. Test multiple concurrent requests
3. Explore MongoDB to see saved jobs
4. Plan cloud deployment to GCP + GKE

Let me know if you hit any issues! 🚀
