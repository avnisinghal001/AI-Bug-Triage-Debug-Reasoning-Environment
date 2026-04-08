---
title: AI Bug Triage
colorFrom: blue
colorTo: indigo
sdk: docker
pinned: false
license: mit
---

# AI Bug Triage & Debug Reasoning Environment

A production-ready OpenEnv-compatible environment that simulates real-world software engineering bug triage workflows. This environment trains and evaluates AI agents on their ability to classify bugs, assign priorities, route tickets to appropriate teams, and suggest meaningful fixes.

## Real-World Relevance

Bug triage is a critical skill in software engineering. Engineering teams receive hundreds of bug reports daily that must be:
- **Classified** by type (frontend, backend, database, security, etc.)
- **Prioritized** based on severity and business impact
- **Routed** to the appropriate engineering team
- **Debugged** with actionable fix suggestions

This environment simulates that exact workflow, making it highly applicable to real engineering operations, incident management, and DevOps automation.

## Environment Overview

The environment follows the OpenEnv API specification:
- `reset()` - Initialize a new bug triage task
- `state()` - Get current observation (bug report and context)
- `step(action)` - Submit triage decision and receive reward

## Task Structure

### Difficulty Levels

**Easy Tasks**
- Focus: Bug classification only
- Reward: 1.0 for correct category, 0.0 otherwise
- Example: Classify if a bug is frontend_crash, backend_api_failure, or database_issue

**Medium Tasks**
- Focus: Classification + Priority + Routing
- Reward breakdown:
  - Category: 0.4
  - Priority: 0.3
  - Route: 0.3
- Example: Classify bug, assign high/medium/low priority, route to correct team

**Hard Tasks**
- Focus: Full triage including fix suggestions
- Reward breakdown:
  - Category: 0.2
  - Priority: 0.15
  - Route: 0.15
  - Fix suggestion (keyword matching): 0.5
- Example: Complete triage with actionable debugging suggestions

### Task Categories

- `frontend_crash` - UI rendering issues, component failures
- `backend_api_failure` - API endpoint errors, request/response issues
- `database_issue` - Query problems, connection issues
- `null_reference_bug` - Null pointer/reference errors
- `auth_bug` - Authentication and authorization failures
- `performance_issue` - Slow queries, timeout issues
- `memory_leak` - Resource management problems
- `security_vulnerability` - Security risks, injection attacks

## API Endpoints

### Health Check
```bash
GET /health
```

### Reset Environment
```bash
POST /reset
{
  "difficulty": "easy|medium|hard",
  "task_id": "optional_task_id"
}
```

### Get State
```bash
GET /state/{episode_id}
```

### Submit Action
```bash
POST /step
{
  "episode_id": "uuid",
  "action": {
    "category": "frontend_crash",
    "priority": "high",
    "route_to": "frontend_team",
    "fix_suggestion": "Add null checks and error boundaries"
  }
}
```

## Reward Logic

The grading system is difficulty-dependent:

**Easy**: Binary classification
- Correct category = 1.0
- Incorrect = 0.0

**Medium**: Multi-component scoring
- Category (40%) + Priority (30%) + Route (30%)
- Total reward = sum of component scores

**Hard**: Comprehensive evaluation
- Category (20%) + Priority (15%) + Route (15%) + Fix (50%)
- Fix scoring uses keyword matching with partial credit
- Keywords are matched case-insensitively
- Score scales proportionally to keyword coverage

## Installation & Setup

### Local Development

```bash
# Clone repository
git clone <repo-url>
cd AI-Bug

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment variables
cp .env.example .env

# Run the server
python app.py
```

The server will start on `http://localhost:7860`

### Docker Deployment

```bash
# Build image
docker build -t ai-bug-triage .

# Run container
docker run -p 7860:7860 ai-bug-triage
```

## Running Inference

The inference script runs all tasks and outputs results in the exact format required by OpenEnv:

```bash
# Make sure server is running first
python app.py

# In another terminal, run inference
python inference.py
```

### Sample Output

```
[START] task=easy_001 env=ai-bug-triage model=rule-based
[STEP] step=1 action=category=frontend_crash,priority=medium,route_to=frontend_team reward=1.00 done=true error=null
[END] success=true steps=1 rewards=1.00

[START] task=medium_001 env=ai-bug-triage model=rule-based
[STEP] step=1 action=category=frontend_crash,priority=high,route_to=frontend_team reward=1.00 done=true error=null
[END] success=true steps=1 rewards=1.00

[START] task=hard_001 env=ai-bug-triage model=rule-based
[STEP] step=1 action=category=memory_leak,priority=high,route_to=platform_team reward=0.80 done=true error=null
[END] success=true steps=1 rewards=0.80
```

## Testing

### Health Check
```bash
curl http://localhost:7860/health
```

Expected response:
```json
{
  "status": "healthy",
  "service": "AI Bug Triage Environment",
  "version": "1.0.0"
}
```

### Manual Task Execution
```bash
# Reset environment
curl -X POST http://localhost:7860/reset \
  -H "Content-Type: application/json" \
  -d '{"difficulty": "easy", "task_id": "easy_001"}'

# Get state (use episode_id from reset response)
curl http://localhost:7860/state/{episode_id}

# Submit action
curl -X POST http://localhost:7860/step \
  -H "Content-Type: application/json" \
  -d '{
    "episode_id": "{episode_id}",
    "action": {
      "category": "frontend_crash",
      "priority": "medium",
      "route_to": "frontend_team",
      "fix_suggestion": ""
    }
  }'
```

## Project Structure

```
AI-Bug/
├── app.py                 # FastAPI application
├── inference.py           # Inference runner script
├── requirements.txt       # Python dependencies
├── Dockerfile            # Docker configuration
├── openenv.yaml          # Environment metadata
├── .env.example          # Environment variable template
├── README.md             # This file
├── src/
│   ├── models.py         # Pydantic models
│   ├── env.py            # Environment logic
│   ├── task_loader.py    # Task loading utilities
│   ├── graders.py        # Reward calculation
│   └── llm_agent.py      # Baseline agent
└── tasks/
    ├── easy.json         # Easy difficulty tasks
    ├── medium.json       # Medium difficulty tasks
    └── hard.json         # Hard difficulty tasks
```

## Common Issues & Fixes

### Port Already in Use
```bash
# Windows
netstat -ano | findstr :7860
taskkill /PID <process_id> /F

# Linux/Mac
lsof -i :7860
kill -9 <process_id>
```

### Import Errors
Ensure you're in the project root directory when running:
```bash
cd AI-Bug
python app.py
python inference.py
```

### Module Not Found
Make sure all dependencies are installed:
```bash
pip install -r requirements.txt
```

### Connection Refused
Ensure the server is running before running inference:
```bash
# Terminal 1
python app.py

# Terminal 2 (wait for server to start)
python inference.py
```

## Environment Variables

- `API_BASE_URL` - Base URL for API calls (default: http://localhost:7860)
- `MODEL_NAME` - Model identifier for logging (default: rule-based)
- `HF_TOKEN` - **REQUIRED** Hugging Face token (no default, must be set)
- `OPENAI_API_KEY` - Optional OpenAI API key for LLM-based agents
- `PORT` - Server port (default: 7860)

**Important**: The `HF_TOKEN` environment variable is mandatory. The inference script will exit with an error if it's not set.

## Contributing

This is a hackathon submission. The codebase is designed to be:
- Clean and readable
- Production-ready
- Easy to extend with new tasks
- Compatible with OpenEnv standards

## License

MIT License - Feel free to use for research and development.
