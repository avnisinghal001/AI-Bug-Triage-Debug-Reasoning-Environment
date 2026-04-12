import requests
import os
import sys
import subprocess
import time
from dotenv import load_dotenv

load_dotenv()


class InferenceRunner:
    _EPS = 1e-6

    def __init__(self, base_url: str, model_name: str, hf_token: str, llm_api_base_url: str = None):
        self.base_url = base_url.rstrip("/")
        self.model_name = model_name
        self.hf_token = hf_token
        self.llm_api_base_url = llm_api_base_url
        self.rewards_history = []
        self.server_process = None

    def _health_url(self) -> str:
        return f"{self.base_url}/health"

    def _is_server_ready(self) -> bool:
        try:
            response = requests.get(self._health_url(), timeout=2)
            return response.ok
        except requests.RequestException:
            return False

    def _is_local_server_target(self) -> bool:
        return self.base_url in {"http://localhost:7860", "http://127.0.0.1:7860"}

    def ensure_server(self):
        if self._is_server_ready():
            return

        if not self._is_local_server_target():
            raise RuntimeError(f"Environment server is unavailable at {self.base_url}")

        self.server_process = subprocess.Popen(
            [sys.executable, "app.py"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        deadline = time.time() + 20
        while time.time() < deadline:
            if self._is_server_ready():
                return
            time.sleep(0.5)

        raise RuntimeError(f"Environment server failed to start at {self.base_url}")

    def run_task(self, difficulty: str, task_id: str):
        env_name = "ai-bug-triage"
        
        print(f"[START] task={task_id} env={env_name} model={self.model_name}")
        
        try:
            reset_response = requests.post(
                f"{self.base_url}/reset",
                json={"difficulty": difficulty, "task_id": task_id}
            )
            reset_response.raise_for_status()
            reset_data = reset_response.json()
            episode_id = reset_data["episode_id"]
            
            state_response = requests.get(f"{self.base_url}/state/{episode_id}")
            state_response.raise_for_status()
            state_data = state_response.json()
            
            from src.llm_agent import LLMAgent
            agent = LLMAgent(
                model_name=self.model_name,
                api_base_url=self.llm_api_base_url,
                hf_token=self.hf_token
            )
            action = agent.solve(
                state_data["bug_report"],
                state_data["context"],
                difficulty
            )
            
            step_response = requests.post(
                f"{self.base_url}/step",
                json={
                    "episode_id": episode_id,
                    "action": {
                        "category": action.category,
                        "priority": action.priority,
                        "route_to": action.route_to,
                        "fix_suggestion": action.fix_suggestion
                    }
                }
            )
            step_response.raise_for_status()
            step_data = step_response.json()
            
            reward = step_data["reward"]
            done = step_data["done"]
            
            action_str = f"category={action.category},priority={action.priority},route_to={action.route_to}"
            print(f"[STEP] step=1 action={action_str} reward={reward:.6f} done={str(done).lower()} error=null")
            
            success = reward > 0.0
            rewards_str = f"{reward:.6f}"
            
            print(f"[END] success={str(success).lower()} steps=1 rewards={rewards_str}")
            
        except Exception as e:
            print(f"[STEP] step=1 action=null reward={self._EPS:.6f} done=true error={str(e)}")
            print(f"[END] success=false steps=1 rewards={self._EPS:.6f}")

    def close(self):
        if self.server_process and self.server_process.poll() is None:
            self.server_process.terminate()
            try:
                self.server_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.server_process.kill()
                self.server_process.wait(timeout=5)


def main():
    # Environment API (local server)
    env_base_url = os.getenv("ENV_BASE_URL", "http://localhost:7860")
    
    # LLM API (Hugging Face router)
    llm_api_base_url = os.getenv("API_BASE_URL", "")
    model_name = os.getenv("MODEL_NAME", "rule-based")
    hf_token = os.getenv("HF_TOKEN")
    
    if hf_token is None:
        print("ERROR: HF_TOKEN environment variable is required but not set")
        sys.exit(1)
    
    runner = InferenceRunner(env_base_url, model_name, hf_token, llm_api_base_url)
    runner.ensure_server()
    
    tasks = [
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
    
    for difficulty, task_id in tasks:
        runner.run_task(difficulty, task_id)
        print()

    runner.close()


if __name__ == "__main__":
    main()
