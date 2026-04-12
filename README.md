# AI Bug Triage Environment

> An OpenEnv-compatible AI environment that trains and evaluates agents on real-world software engineering bug triage workflows.

---

## What Is This Project?

Bug triage is one of the most critical and time-consuming tasks in software engineering. Every day, engineering teams receive dozens to hundreds of bug reports that need to be:

- **Classified** by type (frontend crash, database issue, security vulnerability, etc.)
- **Prioritized** by severity and business impact
- **Routed** to the right team
- **Investigated** with an actionable fix suggestion

This project builds an environment where AI agents can learn and be evaluated on exactly that workflow. It follows the **OpenEnv API specification**, making it compatible with standardized AI training and evaluation pipelines.

The environment exposes three core operations:

| Operation | Endpoint | Description |
|-----------|----------|-------------|
| `reset()` | `POST /reset` | Start a new bug triage episode |
| `state()` | `GET /state/{episode_id}` | Get the current bug report and context |
| `step(action)` | `POST /step` | Submit a triage decision and receive a reward |

---

## Architecture Overview

```mermaid
graph TD
    A["inference.py\n(LLM Agent + Logging)"] -->|"POST /reset"| B
    A -->|"GET /state/{episode_id}"| B
    A -->|"POST /step"| B

    subgraph B["app.py — FastAPI Server (port 7860)"]
        direction TB
        R["POST /reset\nBugTriageEnv.reset()"]
        S["GET /state\nBugTriageEnv.state()"]
        ST["POST /step\nBugTriageEnv.step()"]
    end

    R --> TL["TaskLoader\ntask_loader.py"]
    TL --> TD["tasks/\neasy.json\nmedium.json\nhard.json"]

    S --> ENV["BugTriageEnv\nenv.py\n(episode store)"]

    ST --> GR["Grader\ngraders.py\nReward calculation"]
    GR --> MD["Models\nmodels.py\nPydantic schemas"]

    subgraph HF["HuggingFace Router"]
        LLM["Qwen2.5-72B-Instruct\n(or any OpenAI-compatible model)"]
    end

    A -->|"chat.completions.create"| HF
    A -->|"fallback"| RB["🔧 Rule-Based Logic\nKeyword matching"]
```

---

## Project Structure

```
AI-Bug/
├── app.py                  # FastAPI server — the main entry point
├── inference.py            # Inference runner (LLM agent + logging)
├── openenv.yaml            # OpenEnv specification metadata
├── Dockerfile              # Container configuration
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variable template
│
├── src/                    # Core business logic
│   ├── models.py           # Pydantic request/response schemas
│   ├── env.py              # BugTriageEnv — episode lifecycle
│   ├── task_loader.py      # Loads and caches JSON task files
│   ├── graders.py          # Reward calculation per difficulty
│   └── llm_agent.py        # Baseline agent (LLM + rule-based fallback)
│
└── tasks/                  # Task definitions (ground truth data)
    ├── easy.json           # 3 easy tasks (classification only)
    ├── medium.json         # 3 medium tasks (classification + priority + routing)
    └── hard.json           # 3 hard tasks (full triage + fix suggestion)
```

---

## Difficulty Levels & Scoring

The environment has three difficulty levels, each adding more complexity to the triage decision and adjusting the scoring weights accordingly.

### Easy : Bug Classification

The agent must identify the correct bug category. No priority or routing required.

| Component | Weight |
|-----------|--------|
| Category  | 100%   |

```
Correct category  → reward = 0.99
Wrong category    → reward = 0.01
```

```mermaid
pie title Easy — Score Breakdown
    "Category" : 100
```

### Medium : Classification + Priority + Routing

The agent must classify the bug, assign a priority level, and route it to the right team.

| Component | Weight |
|-----------|--------|
| Category  | 40%    |
| Priority  | 30%    |
| Route     | 30%    |

```
All correct  → reward = 0.99
2 of 3       → reward ≈ 0.70
1 of 3       → reward ≈ 0.30–0.40
None correct → reward = 0.01
```

```mermaid
pie title Medium — Score Breakdown
    "Category (40%)" : 40
    "Priority (30%)" : 30
    "Route To (30%)" : 30
```

### Hard : Full Triage with Fix Suggestion

The agent must do everything from medium, plus provide a meaningful fix suggestion. The fix is evaluated by keyword matching against a reference answer.

| Component        | Weight |
|------------------|--------|
| Category         | 20%    |
| Priority         | 15%    |
| Route            | 15%    |
| Fix Suggestion   | 50%    |

Fix scoring is proportional: `score = 0.5 × (keywords_matched / total_keywords)`

> All rewards are clamped to the open interval `(0.01, 0.99)` to avoid boundary values.

```mermaid
pie title Hard — Score Breakdown
    "Fix Suggestion (50%)" : 50
    "Category (20%)" : 20
    "Priority (15%)" : 15
    "Route To (15%)" : 15
```

---

## Bug Categories

| Category | Description |
|----------|-------------|
| `frontend_crash` | UI rendering failures, component crashes, unresponsive elements |
| `backend_api_failure` | API endpoint errors, request/response failures |
| `database_issue` | Query problems, connection pool exhaustion |
| `null_reference_bug` | Null pointer exceptions, missing property access |
| `auth_bug` | Authentication failures, session/token issues |
| `performance_issue` | Slow queries, timeouts, lag |
| `memory_leak` | Heap growth, unreleased event listeners, resource leaks |
| `security_vulnerability` | SQL injection, XSS, CSRF, unvalidated input |

---

## Routing Teams

| Team | Handles |
|------|---------|
| `frontend_team` | UI/UX bugs, rendering crashes |
| `backend_team` | API failures, auth bugs, null references |
| `database_team` | Query and connection issues |
| `platform_team` | Performance and memory issues |
| `security_team` | Security vulnerabilities |

```mermaid
graph LR
    FC["frontend_crash"] --> FT["frontend_team"]
    BAF["backend_api_failure"] --> BT["backend_team"]
    NRB["null_reference_bug"] --> BT
    AB["auth_bug"] --> BT
    DI["database_issue"] --> DT["database_team"]
    PI["performance_issue"] --> PT["platform_team"]
    ML["memory_leak"] --> PT
    SV["security_vulnerability"] --> ST["security_team"]
```

---

## Task Examples

### Easy Task (`easy_001`)
```json
{
  "task_id": "easy_001",
  "bug_report": "Users are reporting that the login button is not responding when clicked on the main page",
  "context": "The UI team noticed multiple users complaining about clicking the login button with no response",
  "category": "frontend_crash",
  "priority": "medium",
  "route_to": "frontend_team"
}
```

### Hard Task (`hard_002`)
```json
{
  "task_id": "hard_002",
  "bug_report": "SQL injection vulnerability found in the user search endpoint allowing unauthorized data access",
  "context": "Security audit revealed that user input is not being sanitized in search queries. High severity security risk.",
  "category": "security_vulnerability",
  "priority": "high",
  "route_to": "security_team",
  "fix_keywords": ["sanitize", "parameterized", "prepared statements", "input validation", "sql injection"],
  "reference_fix": "Use parameterized queries or prepared statements and implement input validation to sanitize all user inputs"
}
```

---

## API Reference

### `GET /health`

Returns service health status.

```json
{
  "status": "healthy",
  "service": "AI Bug Triage Environment",
  "version": "1.0.0"
}
```

---

### `POST /reset`

Starts a new episode. Returns an `episode_id` used in all subsequent calls.

**Request:**
```json
{
  "difficulty": "easy",
  "task_id": "easy_001"
}
```

- `difficulty`: `"easy"` | `"medium"` | `"hard"` (default: `"easy"`)
- `task_id`: optional — omit to get a random task

**Response:**
```json
{
  "episode_id": "3f2a8c1d-...",
  "task_id": "easy_001",
  "difficulty": "easy",
  "message": "Environment reset successfully"
}
```

---

### `GET /state/{episode_id}`

Returns the full observation for an active episode.

**Response:**
```json
{
  "episode_id": "3f2a8c1d-...",
  "task_id": "easy_001",
  "difficulty": "easy",
  "bug_report": "Users are reporting that the login button is not responding...",
  "context": "The UI team noticed multiple users complaining...",
  "allowed_categories": ["frontend_crash", "backend_api_failure", "database_issue", ...],
  "allowed_priorities": ["low", "medium", "high"],
  "allowed_routes": ["frontend_team", "backend_team", "database_team", "platform_team", "security_team"],
  "done": false,
  "current_step": 0,
  "max_steps": 1
}
```

---

### `POST /step`

Submits a triage action and returns the reward with detailed feedback.

**Request:**
```json
{
  "episode_id": "3f2a8c1d-...",
  "action": {
    "category": "frontend_crash",
    "priority": "medium",
    "route_to": "frontend_team",
    "fix_suggestion": "Add error boundary and null checks for undefined props"
  }
}
```

**Response:**
```json
{
  "episode_id": "3f2a8c1d-...",
  "reward": 0.99,
  "done": true,
  "feedback": {
    "category_correct": true,
    "priority_correct": true,
    "route_correct": true,
    "fix_keywords_matched": ["null", "error"],
    "category_score": 0.99,
    "priority_score": 0.99,
    "route_score": 0.99,
    "fix_score": 0.4
  },
  "message": "Step completed successfully"
}
```

---

## How the Agent Works

The `LLMAgent` (in `src/llm_agent.py`) and the inference runner (`inference.py`) use a two-tier approach:

```mermaid
flowchart TD
    A["Bug Report + Context + Difficulty"] --> B{"HF_TOKEN &\nAPI_BASE_URL set?"}

    B -- Yes --> C["Call LLM\nchat.completions.create\nQwen2.5-72B-Instruct"]
    C --> D{"Response\nparsed OK?"}
    D -- Yes --> G["AgentAction\ncategory, priority,\nroute_to, fix_suggestion"]
    D -- No --> E["Rule-Based Fallback"]

    B -- No --> E
    E --> F["Keyword scan\non bug_report + context"]
    F --> G
```

### Tier 1: LLM via HuggingFace Router

When `HF_TOKEN` and `API_BASE_URL` are set, the agent sends the bug report to an LLM using the OpenAI-compatible client:

```
System: "You are an expert software engineer performing AI bug triage."

User:   Bug Report: <bug_report>
        Context: <context>
        Difficulty: <difficulty>
```

The LLM responds in a structured format:
```
Category: frontend_crash
Priority: medium
Route To: frontend_team
Fix Suggestion: Add error boundary component and null checks
```

Default model: `Qwen/Qwen2.5-72B-Instruct` via `https://router.huggingface.co/v1`

### Tier 2: Rule-Based Fallback

If the LLM call fails or is unavailable, the agent falls back to keyword matching:

- **Category**: Scans for keywords like `"database"`, `"auth"`, `"memory"`, `"security"`, etc.
- **Priority**: Detects urgency words like `"critical"`, `"production down"`, `"crash"`
- **Routing**: Deterministic map from category to team
- **Fix**: Pre-defined template per category

---

## Request/Response Lifecycle (End-to-End)

```mermaid
sequenceDiagram
    participant I as inference.py
    participant A as app.py (FastAPI)
    participant TL as TaskLoader
    participant G as Grader
    participant LLM as LLM (HuggingFace)

    I->>A: POST /reset {difficulty, task_id}
    A->>TL: get_task("easy", "easy_001")
    TL-->>A: task data (bug_report, context, ground_truth)
    A-->>I: {episode_id, task_id, difficulty}

    I->>A: GET /state/{episode_id}
    A-->>I: {bug_report, context, allowed_categories, ...}

    I->>LLM: chat.completions.create(bug_report, context)
    LLM-->>I: Category / Priority / Route To / Fix Suggestion

    I->>A: POST /step {episode_id, action}
    A->>G: grade(action, ground_truth, difficulty)
    G-->>A: reward=0.99, feedback={...}
    A-->>I: {reward: 0.99, done: true, feedback}

    Note over I: print [START] [STEP] [END]
```

---

## Inference Output Format

The inference script emits exactly three line types per task, as required by the OpenEnv evaluation harness:

```
[START] task=easy_001 env=ai-bug-triage model=Qwen/Qwen2.5-72B-Instruct
[STEP] step=1 action=category=frontend_crash,priority=medium,route_to=frontend_team reward=0.99 done=true error=null
[END] success=true steps=1 score=0.99 rewards=0.99

[START] task=medium_002 env=ai-bug-triage model=Qwen/Qwen2.5-72B-Instruct
[STEP] step=1 action=category=auth_bug,priority=high,route_to=backend_team reward=0.99 done=true error=null
[END] success=true steps=1 score=0.99 rewards=0.99

[START] task=hard_001 env=ai-bug-triage model=Qwen/Qwen2.5-72B-Instruct
[STEP] step=1 action=category=memory_leak,priority=high,route_to=platform_team reward=0.80 done=true error=null
[END] success=true steps=1 score=0.80 rewards=0.80
```

---

## Installation & Setup

### Prerequisites

- Python 3.11+
- A Hugging Face account and API token

### Local Setup

```bash
# 1. Navigate to project directory
cd AI-Bug

# 2. Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate        # Linux/Mac
# .venv\Scripts\activate         # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment variables
cp .env.example .env
# Edit .env and set HF_TOKEN=your_token_here

# 5. Start the server
python app.py
# → Server starts at http://localhost:7860
```

### Running Inference

The inference script auto-starts the server if it is not already running, then runs all 9 tasks:

```bash
python inference.py
```

Or run them separately in two terminals:

```bash
# Terminal 1
python app.py

# Terminal 2
python inference.py
```

### Docker

```bash
# Build
docker build -t ai-bug-triage .

# Run
docker run -p 7860:7860 \
  -e HF_TOKEN=your_token_here \
  ai-bug-triage
```

---

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `HF_TOKEN` | **Yes** | — | Hugging Face / LLM API key |
| `API_BASE_URL` | No | `https://router.huggingface.co/v1` | LLM API base URL |
| `MODEL_NAME` | No | `Qwen/Qwen2.5-72B-Instruct` | LLM model identifier |
| `ENV_BASE_URL` | No | `http://localhost:7860` | Environment server URL |
| `PORT` | No | `7860` | Server port |

---

## Manual Testing

### Health Check
```bash
curl http://localhost:7860/health
```

### Run a Single Task Manually
```bash
# Step 1: Reset
curl -X POST http://localhost:7860/reset \
  -H "Content-Type: application/json" \
  -d '{"difficulty": "hard", "task_id": "hard_002"}'

# Step 2: Get state (replace <episode_id> with value from above)
curl http://localhost:7860/state/<episode_id>

# Step 3: Submit action
curl -X POST http://localhost:7860/step \
  -H "Content-Type: application/json" \
  -d '{
    "episode_id": "<episode_id>",
    "action": {
      "category": "security_vulnerability",
      "priority": "high",
      "route_to": "security_team",
      "fix_suggestion": "Use parameterized queries and sanitize all user inputs to prevent SQL injection"
    }
  }'
```
---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `HF_TOKEN is required` | Set the `HF_TOKEN` env variable before running inference |
| Port 7860 in use | `lsof -i :7860` then `kill -9 <pid>` (Linux/Mac) or `netstat -ano \| findstr :7860` then `taskkill /PID <pid> /F` (Windows) |
| `Module not found` | Run from the project root: `cd AI-Bug && python app.py` |
| Connection refused during inference | Start `python app.py` first, wait for "Application startup complete", then run inference |
| LLM returns empty response | Rule-based fallback activates automatically |

---

## Reward Calculation Flow

```mermaid
flowchart TD
    A["POST /step\n{episode_id, action}"] --> B["BugTriageEnv.step()"]
    B --> C{"Episode\ndone?"}
    C -- Yes --> Z["return reward=0.01\nmessage: already completed"]
    C -- No --> D["Grader.grade(action, task, difficulty)"]

    D --> E{"difficulty?"}

    E -- easy --> F["grade_easy()\ncategory match?\n→ 1.0 or 0.0"]
    E -- medium --> G["grade_medium()\ncategory × 0.4\npriority × 0.3\nroute × 0.3"]
    E -- hard --> H["grade_hard()\ncategory × 0.2\npriority × 0.15\nroute × 0.15\nfix keywords × 0.5"]

    H --> KW["_score_fix_suggestion()\nkeywords_matched / total\n× 0.5"]

    F --> CLAMP["_open_interval()\nclamp to 0.01–0.99"]
    G --> CLAMP
    KW --> CLAMP

    CLAMP --> RES["StepResponse\n{reward, done=true, feedback}"]
```
