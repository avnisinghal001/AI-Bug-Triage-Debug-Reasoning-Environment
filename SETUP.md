# QUICK START GUIDE

## Complete Project Setup

This guide will walk you through setting up and running the AI Bug Triage Environment.

---

## Prerequisites

- Python 3.11+ installed
- pip installed
- Git (optional)

---

## Setup Steps

### 1. Set Environment Variables

**CRITICAL**: You must set the `HF_TOKEN` environment variable before running inference.

```bash
# Windows Command Prompt
set HF_TOKEN=your_token_here

# Windows PowerShell
$env:HF_TOKEN="your_token_here"

# Linux/Mac
export HF_TOKEN=your_token_here
```

Or create a `.env` file:
```bash
cp .env.example .env
# Edit .env and add your HF_TOKEN
```

### 2. Verify Project Structure

```bash
python verify_project.py
```

### 2. Verify Project Structure

```bash
python verify_project.py
```

This will check that all files are in place and imports work correctly.

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

Or use the batch script on Windows:
```bash
run_server.bat
```

### 4. Start the Server

**Option A: Using Python directly**
```bash
python app.py
```

**Option B: Using the batch script (Windows)**
```bash
run_server.bat
```

The server will start on `http://localhost:7860`

You should see output like:
```
INFO:     Started server process [12345]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:7860 (Press CTRL+C to quit)
```

---

## Testing the Setup

### Test 1: Health Check

Open a new terminal and run:

```bash
curl http://localhost:7860/health
```

**Expected output:**
```json
{
  "status": "healthy",
  "service": "AI Bug Triage Environment",
  "version": "1.0.0"
}
```

### Test 2: Manual API Test

```bash
# Reset environment
curl -X POST http://localhost:7860/reset -H "Content-Type: application/json" -d "{\"difficulty\": \"easy\", \"task_id\": \"easy_001\"}"
```

**Expected output:**
```json
{
  "episode_id": "uuid-here",
  "task_id": "easy_001",
  "difficulty": "easy",
  "message": "Environment reset successfully"
}
```

### Test 3: Run Full Inference

**Option A: Using Python directly**
```bash
python inference.py
```

**Option B: Using the batch script (Windows)**
```bash
run_inference.bat
```

**Expected output:**
```
[START] task=easy_001 env=ai-bug-triage model=rule-based
[STEP] step=1 action=category=frontend_crash,priority=medium,route_to=frontend_team reward=1.00 done=true error=null
[END] success=true steps=1 score=1.00 rewards=1.00

[START] task=easy_002 env=ai-bug-triage model=rule-based
[STEP] step=1 action=category=database_issue,priority=high,route_to=database_team reward=1.00 done=true error=null
[END] success=true steps=1 score=1.00 rewards=1.00

... (continues for all 9 tasks)
```

---

## Docker Setup (Alternative)

### Build the Docker Image

```bash
docker build -t ai-bug-triage .
```

### Run the Container

```bash
docker run -p 7860:7860 ai-bug-triage
```

### Test Docker Deployment

```bash
curl http://localhost:7860/health
```

---

## Troubleshooting

### Issue: Port 7860 already in use

**Windows:**
```bash
netstat -ano | findstr :7860
taskkill /PID <process_id> /F
```

**Linux/Mac:**
```bash
lsof -i :7860
kill -9 <process_id>
```

### Issue: Module not found errors

Make sure you're in the project root directory:
```bash
cd AI-Bug
python app.py
```

### Issue: Import errors

Reinstall dependencies:
```bash
pip install --upgrade -r requirements.txt
```

### Issue: Connection refused during inference

1. Make sure the server is running first
2. Wait a few seconds for the server to fully start
3. Then run inference in a separate terminal

---

## Project Commands Summary

| Command | Purpose |
|---------|---------|
| `python verify_project.py` | Verify all files are in place |
| `python app.py` | Start the FastAPI server |
| `python inference.py` | Run inference on all tasks |
| `curl http://localhost:7860/health` | Test server health |
| `docker build -t ai-bug-triage .` | Build Docker image |
| `docker run -p 7860:7860 ai-bug-triage` | Run in Docker |

---

## File Overview

```
AI-Bug/
├── app.py                  ← FastAPI server (START HERE)
├── inference.py            ← Run all tasks
├── verify_project.py       ← Verify setup
├── requirements.txt        ← Dependencies
├── Dockerfile             ← Docker config
├── openenv.yaml           ← Environment spec
├── .env.example           ← Environment variables
├── README.md              ← Full documentation
├── SETUP.md               ← This file
├── run_server.bat         ← Windows server script
├── run_inference.bat      ← Windows inference script
├── src/
│   ├── __init__.py
│   ├── models.py          ← Pydantic models
│   ├── env.py             ← Environment logic
│   ├── task_loader.py     ← Load JSON tasks
│   ├── graders.py         ← Reward calculation
│   └── llm_agent.py       ← Baseline agent
└── tasks/
    ├── easy.json          ← 3 easy tasks
    ├── medium.json        ← 3 medium tasks
    └── hard.json          ← 3 hard tasks
```

---

## Next Steps

1. ✅ Verify project: `python verify_project.py`
2. ✅ Start server: `python app.py`
3. ✅ Test health: `curl http://localhost:7860/health`
4. ✅ Run inference: `python inference.py`
5. 🎉 Submit to hackathon!

---

## Support

For issues or questions:
1. Check README.md for detailed documentation
2. Review the Common Issues section above
3. Verify all files with verify_project.py

Good luck with your hackathon! 🚀
