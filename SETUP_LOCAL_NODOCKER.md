# 🚀 Local Setup Without Docker

Since Docker Hub is unreachable, we'll install MongoDB and Ollama locally on Windows.

---

## ✅ Step 1: Install MongoDB Community (5 min)

### Option A: Using Chocolatey (Easiest)
```powershell
# If you have Chocolatey installed
choco install mongodb-community

# Start MongoDB service
net start MongoDB
```

### Option B: Download Installer
1. Go to: https://www.mongodb.com/try/download/community
2. Select **Windows**, **MSI** format
3. Download and run installer
4. Accept default installation path: `C:\Program Files\MongoDB`
5. MongoDB service starts automatically

### Verify MongoDB is Running
```powershell
# Test connection
mongosh

# Should show:
# test> _
```

Type `exit` to quit.

---

## ✅ Step 2: Install Ollama (2 min)

### Download & Install
1. Go to: https://ollama.ai (or https://github.com/ollama/ollama/releases)
2. Download **Ollama-windows-amd64.exe** (or latest version)
3. Run installer, accept defaults
4. Click "Install"

### Start Ollama Service
```powershell
# Ollama starts automatically after installation
# Or manually start it:
ollama serve
```

**Keep this terminal open** - it runs the Ollama server on `localhost:11434`

### Pull the Model (First Time Only)
```powershell
# Open a NEW terminal (don't close the Ollama server terminal)
ollama pull mistral

# Should take 2-3 minutes
# Expected output: "pulling layers... complete"
```

Verify it's installed:
```powershell
ollama list
# Should show: mistral  latest  ...
```

---

## ✅ Step 3: Install Backend Dependencies

```powershell
cd "c:\Users\asus\100 days Data Science\Medical_Assistant_Chatbot\med-research-assistant\backend"

# Install Python dependencies
pip install -r requirements.txt

# Expected: "Successfully installed ..."
```

---

## ✅ Step 4: Start Backend

```powershell
# Same terminal as Step 3
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Expected output:
# ✅ Medical Research Assistant API initialized
# ✅ Inference worker initialized
# 🔄 Starting inference worker...
# INFO:     Uvicorn running on http://0.0.0.0:8000
```

**Keep this terminal open** - it's your backend server.

---

## ✅ Step 5: Test the System

Open a **NEW terminal**:

```powershell
cd "c:\Users\asus\100 days Data Science\Medical_Assistant_Chatbot\med-research-assistant"

# Install test dependencies
pip install requests

# Run automated test
python test_async_flow.py
```

---

## 📊 Expected Output

```
============================================================
  🧪 ASYNC ARCHITECTURE TEST
  CPU/GPU Task Separation
============================================================

============================================================
  1️⃣  HEALTH CHECK
============================================================

✅ API is healthy
  Service: Medical Research Assistant
  Ollama Model: mistral
  LangSmith Enabled: false

============================================================
  2️⃣  SEND QUERY (CPU/FAST)
============================================================

📍 Step 1: Sending query to /api/chat
Query: What are the latest treatments for type 2 diabetes?

✅ Query completed in 1.45s (expected: 1-2 sec)

📊 Results:
  Job ID: 550e8400-e29b-41d4-a716-446655440000
  Sources Found: 5
  Report Status: 📋 Summary generation in progress...

  Top Source:
    Title: Treatment advances in type 2 diabetes...
    Relevance: 0.92
    Grade: A

============================================================
  3️⃣  POLL FOR RESULTS (GPU/ASYNC)
============================================================

📍 Step 1: Polling job 550e8400... for completion
Polling every 2s, max wait 120s

⏳ Status: pending       | Elapsed:    0.5s
⚙️  Status: processing   | Elapsed:    3.2s
⚙️  Status: processing   | Elapsed:    8.5s
✅ Status: completed     | Elapsed:   15.3s

✅ Job completed!

📋 Summary (first 500 chars):
## Executive Summary

Type 2 diabetes management has evolved significantly with...

📊 Timeline:
  Created:   2024-05-28T12:34:22.123456
  Started:   2024-05-28T12:34:25.654321
  Completed: 2024-05-28T12:34:37.987654

============================================================
  ✅ TEST COMPLETE
============================================================

🎉 All tests passed!

📊 What This Proves:
  ✓ Fast initial response (retrieval on CPU)
  ✓ Non-blocking architecture (LLM on GPU async)
  ✓ Job tracking in MongoDB
  ✓ Polling mechanism works
  ✓ Cloud-ready (in-memory queue auto-switches to Pub/Sub)
```

---

## 🎯 Terminal Layout

Keep these 4 terminals open side-by-side:

```
Terminal 1          Terminal 2           Terminal 3          Terminal 4
┌──────────────┐   ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
│  MongoDB     │   │   Ollama     │   │   Backend    │   │   Tests      │
│              │   │              │   │              │   │              │
│ (Running)    │   │ (Running)    │   │ (Running)    │   │ (Results)    │
│              │   │              │   │              │   │              │
│ mongosh      │   │ ollama serve │   │ uvicorn main │   │ test_async.. │
│              │   │              │   │              │   │              │
└──────────────┘   └──────────────┘   └──────────────┘   └──────────────┘
```

---

## ❌ Troubleshooting

### MongoDB won't start
```powershell
# Check if service is running
net start MongoDB

# If it says "The requested service has already been started"
# Then it's already running! ✅

# If it fails, reinstall:
choco uninstall mongodb-community
choco install mongodb-community
```

### Ollama connection refused
```powershell
# Check if process is running
tasklist | findstr ollama

# If not found, start it manually:
ollama serve

# If port 11434 is in use:
netstat -ano | findstr :11434
taskkill /PID {PID} /F
ollama serve
```

### Backend startup errors
```powershell
# Check Python path
python --version

# Reinstall requirements
cd backend
pip install --upgrade -r requirements.txt

# Try with full uvicorn path
python -m uvicorn main:app --reload
```

### Test script fails to connect
```powershell
# Verify backend is running
curl http://localhost:8000/health

# Should return JSON with "status": "healthy"
```

---

## 🔄 Working with the System

### Send a Custom Query (Manual Testing)
```powershell
# Terminal 4
curl -X POST http://localhost:8000/api/chat `
  -H "Content-Type: application/json" `
  -d '{"query": "Tell me about Alzheimers treatment"}' | jq .
```

### Check Job Status
```powershell
# Replace {job_id} with actual ID from response
curl http://localhost:8000/api/inference/{job_id} | jq .
```

### View MongoDB Jobs
```powershell
# In MongoDB terminal or new terminal
mongosh

use medical_research
db.inference_jobs.find().pretty()

# Filter by status
db.inference_jobs.find({status: "completed"}).pretty()
```

---

## ✅ Success Checklist

- [ ] MongoDB running (`mongosh` connects)
- [ ] Ollama running (`ollama list` shows mistral)
- [ ] Backend running (health check returns 200)
- [ ] Test completes without errors
- [ ] Job status goes: pending → processing → completed
- [ ] Final summary is displayed

---

## 🚀 Next Steps

Once local testing works:

1. **Test with multiple queries** - Verify concurrent processing
2. **Test with different models** - Try `neural-chat` (faster)
3. **Check MongoDB** - Verify jobs are being stored
4. **Review logs** - Understand the workflow
5. **Prepare for cloud** - Plan GKE deployment

---

## 💡 Performance Tips

### Make Ollama Faster
```powershell
# Use smaller, faster model
ollama pull neural-chat  # ~5-10s per query

# Or stick with mistral (better quality, ~15-30s per query)
```

### MongoDB Performance
MongoDB runs fast locally on Windows - no optimization needed.

### CPU vs GPU
- **CPU mode** (current): ~15-30s per query
- **GPU mode** (if NVIDIA GPU available): ~5-15s per query

---

## 📚 Reference Commands

```powershell
# Check all services
Get-Service | grep -E "(MongoDB|Ollama)"

# View Windows Services
services.msc

# Stop MongoDB (if needed)
net stop MongoDB

# Stop Ollama (close terminal or Ctrl+C)

# Clear MongoDB data (⚠️ deletes all jobs)
mongosh
db.inference_jobs.deleteMany({})
exit
```

---

## Questions?

All components are now **local and self-contained**:
- ✅ MongoDB: Windows service
- ✅ Ollama: Windows application  
- ✅ Backend: Python process
- ✅ No Docker, no internet needed (after initial setup)

Good luck! 🚀
