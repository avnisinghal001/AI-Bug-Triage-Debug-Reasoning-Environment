"""
Inference Script for AI Bug Triage
===================================
MANDATORY
- Before submitting, ensure the following variables are defined in your environment configuration:
    API_BASE_URL   The API endpoint for the LLM.
    MODEL_NAME     The model identifier to use for inference.
    HF_TOKEN       Your Hugging Face / API key.

- Defaults are set only for API_BASE_URL and MODEL_NAME
    (and should reflect your active inference setup):
    API_BASE_URL = os.getenv("API_BASE_URL", "https://router.huggingface.co/v1")
    MODEL_NAME = os.getenv("MODEL_NAME", "Qwen/Qwen2.5-72B-Instruct")

- The inference script must be named `inference.py` and placed in the root directory of the project
- Participants must use OpenAI Client for all LLM calls using above variables

STDOUT FORMAT
- The script must emit exactly three line types to stdout, in this order:

    [START] task=<task_name> env=<benchmark> model=<model_name>
    [STEP]  step=<n> action=<action_str> reward=<0.00> done=<true|false> error=<msg|null>
    [END]   success=<true|false> steps=<n> rewards=<r1,r2,...,rn>

  Rules:
    - One [START] line at episode begin.
    - One [STEP] line per step, immediately after env.step() returns.
    - One [END] line after env.close(), always emitted (even on exception).
    - reward and rewards are formatted to 2 decimal places.
    - done and success are lowercase booleans: true or false.
    - error is the raw last_action_error string, or null if none.
    - All fields on a single line with no newlines within a line.
    - Each task should return score in [0, 1]

  Example:
    [START] task=easy_001 env=ai-bug-triage model=Qwen2.5-72B-Instruct
    [STEP] step=1 action=category=frontend_crash,priority=medium,route_to=frontend_team reward=0.99 done=true error=null
    [END] success=true steps=1 score=0.99 rewards=0.99
"""

import os
import sys
import subprocess
import textwrap
import time
from typing import List, Optional

import requests
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

# LLM API — defaults required per hackathon guidelines
API_BASE_URL = os.getenv("API_BASE_URL", "https://router.huggingface.co/v1")
MODEL_NAME = os.getenv("MODEL_NAME", "Qwen/Qwen2.5-72B-Instruct")
HF_TOKEN = os.getenv("HF_TOKEN")

if HF_TOKEN is None:
    raise ValueError("HF_TOKEN environment variable is required")

# Initialize OpenAI client at module level (per hackathon guidelines)
client = OpenAI(base_url=API_BASE_URL, api_key=HF_TOKEN)

# Environment API (local server)
ENV_BASE_URL = os.getenv("ENV_BASE_URL", "http://localhost:7860")

BENCHMARK = "ai-bug-triage"
MIN_REWARD = 0.01  # scores are clamped to (0.01, 0.99) open interval

TASKS = [
    ("easy", "easy_001"),
    ("easy", "easy_002"),
    ("easy", "easy_003"),
    ("medium", "medium_001"),
    ("medium", "medium_002"),
    ("medium", "medium_003"),
    ("hard", "hard_001"),
    ("hard", "hard_002"),
    ("hard", "hard_003"),
]

SYSTEM_PROMPT = textwrap.dedent("""
    You are an expert software engineer performing AI bug triage.
    Given a bug report and context, classify the bug and suggest routing.

    Respond in this exact format:
    Category: <category>
    Priority: <priority>
    Route To: <team>
    Fix Suggestion: <suggestion>

    Available Categories: frontend_crash, backend_api_failure, database_issue, null_reference_bug, auth_bug, performance_issue, memory_leak, security_vulnerability
    Available Priorities: low, medium, high
    Available Teams: frontend_team, backend_team, database_team, platform_team, security_team
""").strip()

_server_process = None


def log_start(task: str, env: str, model: str) -> None:
    print(f"[START] task={task} env={env} model={model}", flush=True)


def log_step(step: int, action: str, reward: float, done: bool, error: Optional[str]) -> None:
    error_val = error if error else "null"
    done_val = str(done).lower()
    print(
        f"[STEP] step={step} action={action} reward={reward:.2f} done={done_val} error={error_val}",
        flush=True,
    )


def log_end(success: bool, steps: int, score: float, rewards: List[float]) -> None:
    rewards_str = ",".join(f"{r:.2f}" for r in rewards)
    print(
        f"[END] success={str(success).lower()} steps={steps} score={score:.2f} rewards={rewards_str}",
        flush=True,
    )


def ensure_server() -> None:
    global _server_process
    try:
        resp = requests.get(f"{ENV_BASE_URL}/health", timeout=2)
        if resp.ok:
            return
    except requests.RequestException:
        pass

    if ENV_BASE_URL not in {"http://localhost:7860", "http://127.0.0.1:7860"}:
        raise RuntimeError(f"Environment server is unavailable at {ENV_BASE_URL}")

    _server_process = subprocess.Popen(
        [sys.executable, "app.py"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    deadline = time.time() + 20
    while time.time() < deadline:
        try:
            resp = requests.get(f"{ENV_BASE_URL}/health", timeout=2)
            if resp.ok:
                return
        except requests.RequestException:
            pass
        time.sleep(0.5)

    raise RuntimeError(f"Environment server failed to start at {ENV_BASE_URL}")


def get_llm_action(bug_report: str, context: str, difficulty: str) -> dict:
    user_prompt = f"Bug Report: {bug_report}\n\nContext: {context}\n\nDifficulty: {difficulty}"
    try:
        completion = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.0,
        )
        text = (completion.choices[0].message.content or "").strip()
        return _parse_response(text, difficulty)
    except Exception as exc:
        print(f"[DEBUG] LLM request failed: {exc}", flush=True)
        return _rule_based_action(bug_report + " " + context, difficulty)


def _parse_response(text: str, difficulty: str) -> dict:
    category = priority = route_to = fix_suggestion = ""
    for line in text.split("\n"):
        if line.startswith("Category:"):
            category = line.split(":", 1)[1].strip()
        elif line.startswith("Priority:"):
            priority = line.split(":", 1)[1].strip()
        elif line.startswith("Route To:"):
            route_to = line.split(":", 1)[1].strip()
        elif line.startswith("Fix Suggestion:"):
            fix_suggestion = line.split(":", 1)[1].strip()
    if not (category and priority and route_to):
        return _rule_based_action("", difficulty)
    return {
        "category": category,
        "priority": priority,
        "route_to": route_to,
        "fix_suggestion": fix_suggestion,
    }


def _rule_based_action(text: str, difficulty: str) -> dict:
    text_lower = text.lower()
    if any(w in text_lower for w in ["ui", "frontend", "react", "button", "render", "display"]):
        category, route_to = "frontend_crash", "frontend_team"
    elif any(w in text_lower for w in ["database", "sql", "query", "table", "db", "connection"]):
        category, route_to = "database_issue", "database_team"
    elif any(w in text_lower for w in ["auth", "login", "password", "token", "session"]):
        category, route_to = "auth_bug", "backend_team"
    elif any(w in text_lower for w in ["null", "undefined", "reference", "pointer"]):
        category, route_to = "null_reference_bug", "backend_team"
    elif any(w in text_lower for w in ["slow", "performance", "lag", "timeout", "speed"]):
        category, route_to = "performance_issue", "platform_team"
    elif any(w in text_lower for w in ["memory", "leak", "heap", "garbage"]):
        category, route_to = "memory_leak", "platform_team"
    elif any(w in text_lower for w in ["security", "vulnerability", "inject", "xss", "csrf"]):
        category, route_to = "security_vulnerability", "security_team"
    else:
        category, route_to = "backend_api_failure", "backend_team"

    if any(w in text_lower for w in ["critical", "production", "down", "urgent", "crash"]):
        priority = "high"
    elif any(w in text_lower for w in ["important", "affect", "user", "customer"]):
        priority = "medium"
    else:
        priority = "low"

    fixes = {
        "frontend_crash": "Add error boundary component and null checks for undefined props",
        "backend_api_failure": "Add proper error handling and validate request parameters",
        "database_issue": "Add database connection pooling and optimize query with indexes",
        "null_reference_bug": "Add null checks and use optional chaining",
        "auth_bug": "Implement proper JWT validation and refresh token mechanism",
        "performance_issue": "Add caching layer and optimize database queries",
        "memory_leak": "Properly dispose resources and remove event listeners",
        "security_vulnerability": "Sanitize user input and implement CSRF protection",
    }
    fix_suggestion = fixes.get(category, "") if difficulty in ("medium", "hard") else ""
    return {
        "category": category,
        "priority": priority,
        "route_to": route_to,
        "fix_suggestion": fix_suggestion,
    }


def run_task(difficulty: str, task_id: str) -> None:
    rewards: List[float] = []
    steps_taken = 0
    success = False

    log_start(task=task_id, env=BENCHMARK, model=MODEL_NAME)

    try:
        # Reset episode
        reset_resp = requests.post(
            f"{ENV_BASE_URL}/reset",
            json={"difficulty": difficulty, "task_id": task_id},
            timeout=10,
        )
        reset_resp.raise_for_status()
        episode_id = reset_resp.json()["episode_id"]

        # Get state
        state_resp = requests.get(f"{ENV_BASE_URL}/state/{episode_id}", timeout=10)
        state_resp.raise_for_status()
        state = state_resp.json()

        # Get action from LLM (or rule-based fallback)
        action = get_llm_action(state["bug_report"], state["context"], difficulty)
        action_str = (
            f"category={action['category']},"
            f"priority={action['priority']},"
            f"route_to={action['route_to']}"
        )

        # Submit step
        step_resp = requests.post(
            f"{ENV_BASE_URL}/step",
            json={"episode_id": episode_id, "action": action},
            timeout=10,
        )
        step_resp.raise_for_status()
        step_data = step_resp.json()

        reward = float(step_data["reward"])
        done = bool(step_data["done"])
        steps_taken = 1
        rewards.append(reward)

        log_step(step=1, action=action_str, reward=reward, done=done, error=None)

        # reward is already clamped to [0.01, 0.99] by the grader
        success = reward > MIN_REWARD

    except Exception as exc:
        rewards = [MIN_REWARD]
        steps_taken = max(steps_taken, 1)
        log_step(step=steps_taken, action="null", reward=MIN_REWARD, done=True, error=str(exc))

    finally:
        score = rewards[0] if rewards else MIN_REWARD
        log_end(success=success, steps=steps_taken, score=score, rewards=rewards)


def main() -> None:
    ensure_server()

    for difficulty, task_id in TASKS:
        run_task(difficulty, task_id)
        print(flush=True)

    if _server_process and _server_process.poll() is None:
        _server_process.terminate()
        try:
            _server_process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            _server_process.kill()


if __name__ == "__main__":
    main()
