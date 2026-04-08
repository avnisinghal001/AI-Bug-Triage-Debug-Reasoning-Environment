# 🎓 COMPLETE PROJECT WALKTHROUGH
## AI Bug Triage Environment - From Zero to Hero

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 📚 TABLE OF CONTENTS

1. Project Overview & Goals
2. File Structure & Purpose
3. Data Flow: From Start to Finish
4. Component Deep Dive
5. How Everything Connects
6. Request/Response Lifecycle
7. Running & Testing

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 1️⃣ PROJECT OVERVIEW & GOALS

### What is this project?

This is an **OpenEnv-compatible AI environment** that simulates a real-world 
software engineering task: Bug Triage.

### What's the goal?

Train and evaluate AI agents on their ability to:
- Classify bugs (frontend, backend, database, etc.)
- Assign priority (low, medium, high)
- Route to correct team (frontend_team, backend_team, etc.)
- Suggest fixes (for hard tasks)

### How does it work?

It follows the **OpenEnv API pattern**:

1. **reset()** → Start a new bug triage task
2. **state()** → Get the bug report and context
3. **step(action)** → Agent submits solution, gets reward

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 2️⃣ FILE STRUCTURE & PURPOSE

```
AI-Bug/
│
├── 📄 app.py                      ← The FastAPI server (MAIN ENTRY POINT)
│                                     Defines all API endpoints
│                                     Runs on port 7860
│
├── 📄 inference.py                ← Runs tests on all tasks
│                                     Calls the API endpoints
│                                     Uses LLM agent to solve tasks
│
├── 📂 src/                        ← Core logic
│   ├── models.py                  ← Pydantic schemas (request/response)
│   ├── env.py                     ← BugTriageEnv class (the environment)
│   ├── task_loader.py             ← Loads tasks from JSON files
│   ├── graders.py                 ← Calculates rewards
│   └── llm_agent.py               ← AI agent (GPT-4 or rule-based)
│
├── 📂 tasks/                      ← Task definitions
│   ├── easy.json                  ← 3 easy tasks
│   ├── medium.json                ← 3 medium tasks
│   └── hard.json                  ← 3 hard tasks
│
└── 📄 requirements.txt            ← Dependencies
```

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 3️⃣ DATA FLOW: FROM START TO FINISH

### The Complete Journey:

```
┌─────────────────────────────────────────────────────────────────┐
│ 1. START SERVER                                                 │
│    python app.py                                                │
│    → FastAPI loads at http://localhost:7860                     │
│    → Initializes TaskLoader (reads JSON files)                  │
│    → Creates BugTriageEnv instance                              │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│ 2. RUN INFERENCE                                                │
│    python inference.py                                          │
│    → Reads HF_TOKEN (mandatory)                                 │
│    → Reads MODEL_NAME (default: rule-based)                     │
│    → Reads API_BASE_URL (default: localhost:7860)               │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│ 3. FOR EACH TASK (easy_001, easy_002, ..., hard_003)           │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│ 4. RESET ENVIRONMENT                                            │
│    POST /reset                                                  │
│    → Server picks a task from JSON                              │
│    → Creates unique episode_id                                  │
│    → Stores episode in memory                                   │
│    → Returns episode_id, task_id, difficulty                    │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│ 5. GET STATE                                                    │
│    GET /state/{episode_id}                                      │
│    → Returns bug_report, context, allowed_categories, etc.      │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│ 6. AGENT SOLVES THE PROBLEM                                     │
│    → LLMAgent reads bug_report and context                      │
│    → Uses OpenAI GPT-4 (if API key available)                   │
│    → Falls back to rule-based if no API key                     │
│    → Returns: category, priority, route_to, fix_suggestion      │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│ 7. SUBMIT ACTION                                                │
│    POST /step                                                   │
│    → Server grades the action using Grader                      │
│    → Calculates reward (0.0 to 1.0)                             │
│    → Returns reward, done=true, feedback                        │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│ 8. PRINT RESULTS                                                │
│    [START] task=... env=... model=...                           │
│    [STEP] step=1 action=... reward=... done=true error=null    │
│    [END] success=... steps=1 rewards=...                        │
└─────────────────────────────────────────────────────────────────┘
```

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 4️⃣ COMPONENT DEEP DIVE

### 📄 app.py - The FastAPI Server

**What it does:**
- Defines HTTP endpoints
- Creates TaskLoader and BugTriageEnv instances
- Handles requests/responses

**Key endpoints:**

```python
GET  /health              → Health check
POST /reset               → Start new task
GET  /state/{episode_id}  → Get task observation
POST /step                → Submit action, get reward
```

**How it initializes:**

```python
task_loader = TaskLoader(tasks_dir="tasks")  # Loads all JSONs
env = BugTriageEnv(task_loader)              # Creates environment
```

---

### 📄 src/models.py - Data Schemas

**What it does:**
- Defines all request/response structures using Pydantic
- Ensures type safety and validation

**Key models:**

```python
ResetRequest    → Input: difficulty, optional task_id
ResetResponse   → Output: episode_id, task_id, difficulty

StateResponse   → Output: bug_report, context, allowed_*, done, steps

AgentAction     → Input: category, priority, route_to, fix_suggestion
StepRequest     → Input: episode_id, action
StepResponse    → Output: reward, done, feedback
```

---

### 📄 src/task_loader.py - Task Management

**What it does:**
- Reads JSON files on initialization
- Stores tasks in memory (cache)
- Provides methods to retrieve tasks

**How it works:**

```python
loader = TaskLoader("tasks")
loader._load_all_tasks()  # Reads easy.json, medium.json, hard.json

# Get random task
task = loader.get_task("easy")

# Get specific task
task = loader.get_task("easy", "easy_001")
```

---

### 📄 src/env.py - The Environment

**What it does:**
- Implements the OpenEnv API (reset, state, step)
- Manages episodes (in-memory dictionary)
- Orchestrates task execution

**The three key methods:**

```python
# 1. RESET - Start new task
def reset(difficulty, task_id=None):
    episode_id = uuid.uuid4()
    task = task_loader.get_task(difficulty, task_id)
    episodes[episode_id] = {...}
    return {episode_id, task_id, difficulty}

# 2. STATE - Get observation
def state(episode_id):
    episode = episodes[episode_id]
    return StateResponse(
        bug_report=task["bug_report"],
        context=task["context"],
        ...
    )

# 3. STEP - Process action and grade
def step(episode_id, action):
    task = episodes[episode_id]["task"]
    reward, feedback = Grader.grade(action, task, difficulty)
    episodes[episode_id]["done"] = True
    return StepResponse(reward, done=True, feedback)
```

---

### 📄 src/graders.py - Reward Calculation

**What it does:**
- Calculates rewards based on difficulty
- Provides detailed feedback

**Grading logic:**

```python
# EASY: Just category
def grade_easy(action, ground_truth):
    if action.category == ground_truth.category:
        return 1.0
    return 0.0

# MEDIUM: Category + Priority + Route
def grade_medium(action, ground_truth):
    score = 0.0
    if action.category == ground_truth.category:
        score += 0.4
    if action.priority == ground_truth.priority:
        score += 0.3
    if action.route_to == ground_truth.route_to:
        score += 0.3
    return score

# HARD: All fields + keyword matching
def grade_hard(action, ground_truth):
    score = 0.0
    score += 0.2 if category matches
    score += 0.15 if priority matches
    score += 0.15 if route matches
    score += 0.5 * (keywords_matched / total_keywords)
    return score
```

---

### 📄 src/llm_agent.py - The AI Agent

**What it does:**
- Solves bug triage tasks
- Uses OpenAI GPT-4 (if API key available)
- Falls back to rule-based logic

**How it works:**

```python
# Initialize
agent = LLMAgent(model_name="gpt-4")
if OPENAI_API_KEY exists:
    client = OpenAI(api_key=...)

# Solve
def solve(bug_report, context, difficulty):
    if OpenAI available:
        # Use GPT-4
        response = client.chat.completions.create(...)
        return parse_response(response)
    else:
        # Use rule-based
        return rule_based_solve(...)
```

**Rule-based logic:**

```python
def _rule_based_solve(bug_report, context, difficulty):
    # 1. Classify category by keywords
    if "database" in text: category = "database_issue"
    if "auth" in text: category = "auth_bug"
    ...
    
    # 2. Classify priority
    if "critical" in text: priority = "high"
    if "important" in text: priority = "medium"
    ...
    
    # 3. Route to team
    if category == "database_issue": route_to = "database_team"
    ...
    
    # 4. Generate fix (for hard tasks)
    if difficulty == "hard":
        fix_suggestion = get_fix_template(category)
    
    return AgentAction(category, priority, route_to, fix_suggestion)
```

---

### 📄 tasks/*.json - Task Definitions

**What they contain:**

```json
{
  "task_id": "easy_001",
  "bug_report": "The bug description...",
  "context": "Additional context...",
  "category": "frontend_crash",        // Ground truth
  "priority": "medium",                // Ground truth
  "route_to": "frontend_team",         // Ground truth
  "fix_keywords": [...],               // For hard tasks
  "reference_fix": "..."               // For hard tasks
}
```

---

### 📄 inference.py - The Test Runner

**What it does:**
- Runs all 9 tasks
- Calls API endpoints
- Uses LLMAgent to solve
- Prints results in exact format

**The flow:**

```python
# 1. Check HF_TOKEN (mandatory)
hf_token = os.getenv("HF_TOKEN")
if hf_token is None:
    sys.exit(1)

# 2. For each task
for difficulty, task_id in tasks:
    print("[START] ...")
    
    # 3. Reset
    reset_response = POST /reset
    episode_id = reset_response["episode_id"]
    
    # 4. Get state
    state = GET /state/{episode_id}
    
    # 5. Solve with agent
    agent = LLMAgent()
    action = agent.solve(state["bug_report"], state["context"], difficulty)
    
    # 6. Submit
    step_response = POST /step
    reward = step_response["reward"]
    
    # 7. Print
    print("[STEP] ...")
    print("[END] ...")
```

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 5️⃣ HOW EVERYTHING CONNECTS

```
┌──────────────┐
│ inference.py │
└──────┬───────┘
       │ HTTP Requests
       ↓
┌──────────────────────────────────────────┐
│           app.py (FastAPI)               │
│  ┌────────────────────────────────────┐  │
│  │ POST /reset                        │  │
│  │  → BugTriageEnv.reset()            │  │
│  │     → TaskLoader.get_task()        │  │
│  │        → Reads tasks/easy.json     │  │
│  └────────────────────────────────────┘  │
│  ┌────────────────────────────────────┐  │
│  │ GET /state/{episode_id}            │  │
│  │  → BugTriageEnv.state()            │  │
│  │     → Returns StateResponse        │  │
│  └────────────────────────────────────┘  │
│  ┌────────────────────────────────────┐  │
│  │ POST /step                         │  │
│  │  → BugTriageEnv.step()             │  │
│  │     → Grader.grade()               │  │
│  │        → Calculates reward         │  │
│  │     → Returns StepResponse         │  │
│  └────────────────────────────────────┘  │
└──────────────────────────────────────────┘
       ↑
       │ Uses
       │
┌──────┴───────────────────────────────────┐
│ Components                               │
│                                          │
│ • TaskLoader  → tasks/*.json             │
│ • BugTriageEnv → Manages episodes        │
│ • Grader      → Calculates rewards       │
│ • Models      → Validates data           │
└──────────────────────────────────────────┘

Meanwhile, inference.py uses:

┌──────────────────────────────────────────┐
│ LLMAgent                                 │
│  ├─ OpenAI Client (if API key)           │
│  │   → GPT-4 via chat.completions.create │
│  └─ Rule-based fallback                  │
│      → Keyword matching                  │
└──────────────────────────────────────────┘
```

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 6️⃣ REQUEST/RESPONSE LIFECYCLE

### Example: Running task "easy_001"

**Step 1: RESET**
```
Request:  POST /reset
          {"difficulty": "easy", "task_id": "easy_001"}

Internal: 
  → TaskLoader reads tasks/easy.json
  → Finds task with task_id="easy_001"
  → Generates episode_id = "abc-123-def"
  → Stores in memory: episodes["abc-123-def"] = {...}

Response: {"episode_id": "abc-123-def", 
           "task_id": "easy_001", 
           "difficulty": "easy"}
```

**Step 2: STATE**
```
Request:  GET /state/abc-123-def

Internal:
  → Looks up episodes["abc-123-def"]
  → Extracts task data

Response: {
  "episode_id": "abc-123-def",
  "task_id": "easy_001",
  "bug_report": "Users reporting login button not responding...",
  "context": "Multiple users complaining...",
  "allowed_categories": ["frontend_crash", ...],
  "allowed_priorities": ["low", "medium", "high"],
  "allowed_routes": ["frontend_team", ...],
  "done": false,
  "current_step": 0,
  "max_steps": 1
}
```

**Step 3: AGENT SOLVES**
```
LLMAgent receives:
  bug_report = "Users reporting login button not responding..."
  context = "Multiple users complaining..."
  difficulty = "easy"

If using GPT-4:
  → Sends to OpenAI:
    "Analyze this bug report and classify it..."
  → GPT-4 responds:
    "Category: frontend_crash
     Priority: medium
     Route To: frontend_team"
  → Parse response

If using rule-based:
  → Finds "button" keyword → frontend_crash
  → Finds "users" keyword → medium priority
  → Maps frontend_crash → frontend_team

Returns: AgentAction(
  category="frontend_crash",
  priority="medium",
  route_to="frontend_team",
  fix_suggestion=""
)
```

**Step 4: SUBMIT**
```
Request:  POST /step
          {
            "episode_id": "abc-123-def",
            "action": {
              "category": "frontend_crash",
              "priority": "medium",
              "route_to": "frontend_team",
              "fix_suggestion": ""
            }
          }

Internal:
  → Gets ground truth from task:
    {
      "category": "frontend_crash",
      "priority": "medium",
      "route_to": "frontend_team"
    }
  
  → Grader.grade_easy():
    category matches? YES → reward = 1.0
  
  → Marks episode as done
  → Creates feedback

Response: {
  "episode_id": "abc-123-def",
  "reward": 1.0,
  "done": true,
  "feedback": {
    "category_correct": true,
    "category_score": 1.0
  },
  "message": "Step completed successfully"
}
```

**Step 5: PRINT**
```
[START] task=easy_001 env=ai-bug-triage model=gpt-4
[STEP] step=1 action=category=frontend_crash,priority=medium,route_to=frontend_team reward=1.00 done=true error=null
[END] success=true steps=1 rewards=1.00
```

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 7️⃣ RUNNING & TESTING

### Start Server:
```bash
cd AI-Bug
python app.py
```

**What happens:**
1. Imports FastAPI, creates app
2. Loads TaskLoader → reads all JSON files
3. Creates BugTriageEnv instance
4. Starts Uvicorn on port 7860
5. Ready to receive requests

### Run Inference:
```bash
python inference.py
```

**What happens:**
1. Checks HF_TOKEN (exits if missing)
2. Creates InferenceRunner
3. For each of 9 tasks:
   - Calls POST /reset
   - Calls GET /state
   - Uses LLMAgent to solve
   - Calls POST /step
   - Prints results
4. Done!

### Manual Testing:
```bash
# Health check
curl http://localhost:7860/health

# Reset
curl -X POST http://localhost:7860/reset \
  -H "Content-Type: application/json" \
  -d '{"difficulty": "easy", "task_id": "easy_001"}'

# State
curl http://localhost:7860/state/{episode_id}

# Step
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

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 🎓 KEY CONCEPTS SUMMARY

1. **OpenEnv Pattern**: reset() → state() → step() → reward
2. **In-Memory Storage**: Everything stored in Python dictionaries
3. **Episode-Based**: Each task run gets unique episode_id
4. **One-Step Episodes**: Single action per task, then done=true
5. **Difficulty Scaling**: Easy → Medium → Hard with increasing complexity
6. **Grading**: Weighted scoring based on difficulty
7. **Agent Flexibility**: GPT-4 or rule-based, your choice
8. **Type Safety**: Pydantic models everywhere
9. **RESTful API**: Standard HTTP endpoints
10. **Exact Output**: Specific format for hackathon evaluation

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 🎯 THE BIG PICTURE

This project simulates a REAL software engineering workflow:

1. Bug reports come in → bug_report, context
2. Engineer analyzes → LLMAgent
3. Engineer classifies → category
4. Engineer prioritizes → priority
5. Engineer routes → route_to team
6. Engineer suggests fix → fix_suggestion
7. System evaluates quality → Grader → reward

It's not just a toy problem - it mirrors actual DevOps/SRE work!

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🎉 YOU NOW UNDERSTAND THE ENTIRE PROJECT! 🎉
