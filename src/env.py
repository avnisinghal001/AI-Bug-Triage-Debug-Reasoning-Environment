import uuid
from typing import Dict, Optional, Any
from src.task_loader import TaskLoader
from src.graders import Grader
from src.models import AgentAction, StateResponse, StepResponse, FeedbackDetail


class BugTriageEnv:
    _MIN_REWARD = 0.01

    def __init__(self, task_loader: TaskLoader):
        self.task_loader = task_loader
        self.episodes: Dict[str, Dict[str, Any]] = {}
        self.allowed_categories = [
            "frontend_crash", "backend_api_failure", "database_issue",
            "null_reference_bug", "auth_bug", "performance_issue",
            "memory_leak", "security_vulnerability"
        ]
        self.allowed_priorities = ["low", "medium", "high"]
        self.allowed_routes = [
            "frontend_team", "backend_team", "database_team",
            "platform_team", "security_team"
        ]

    def reset(self, difficulty: str, task_id: Optional[str] = None) -> Dict[str, Any]:
        episode_id = str(uuid.uuid4())
        
        task = self.task_loader.get_task(difficulty, task_id)
        if not task:
            raise ValueError(f"No task found for difficulty: {difficulty}")
        
        self.episodes[episode_id] = {
            "task": task,
            "difficulty": difficulty,
            "current_step": 0,
            "max_steps": 1,
            "done": False,
            "reward": 0
        }
        
        return {
            "episode_id": episode_id,
            "task_id": task["task_id"],
            "difficulty": difficulty,
            "message": "Environment reset successfully"
        }

    def state(self, episode_id: str) -> StateResponse:
        if episode_id not in self.episodes:
            raise ValueError(f"Episode {episode_id} not found")
        
        episode = self.episodes[episode_id]
        task = episode["task"]
        
        return StateResponse(
            episode_id=episode_id,
            task_id=task["task_id"],
            difficulty=episode["difficulty"],
            bug_report=task["bug_report"],
            context=task.get("context", ""),
            allowed_categories=self.allowed_categories,
            allowed_priorities=self.allowed_priorities,
            allowed_routes=self.allowed_routes,
            done=episode["done"],
            current_step=episode["current_step"],
            max_steps=episode["max_steps"]
        )

    def step(self, episode_id: str, action: AgentAction) -> StepResponse:
        if episode_id not in self.episodes:
            raise ValueError(f"Episode {episode_id} not found")
        
        episode = self.episodes[episode_id]
        
        if episode["done"]:
            return StepResponse(
                episode_id=episode_id,
                reward=self._MIN_REWARD,
                done=True,
                feedback=FeedbackDetail(),
                message="Episode already completed"
            )
        
        task = episode["task"]
        difficulty = episode["difficulty"]
        
        reward, feedback = Grader.grade(action, task, difficulty)
        
        episode["current_step"] += 1
        episode["done"] = True
        episode["reward"] = reward
        
        return StepResponse(
            episode_id=episode_id,
            reward=reward,
            done=True,
            feedback=feedback,
            message="Step completed successfully"
        )

    def close(self, episode_id: str):
        if episode_id in self.episodes:
            del self.episodes[episode_id]
