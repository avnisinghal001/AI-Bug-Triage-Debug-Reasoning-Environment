import json
import os
from typing import Dict, List, Any, Optional
import random


class TaskLoader:
    def __init__(self, tasks_dir: str = "tasks"):
        self.tasks_dir = tasks_dir
        self.tasks_cache: Dict[str, List[Dict[str, Any]]] = {}
        self._load_all_tasks()

    def _load_all_tasks(self):
        for difficulty in ["easy", "medium", "hard"]:
            file_path = os.path.join(self.tasks_dir, f"{difficulty}.json")
            if os.path.exists(file_path):
                with open(file_path, "r", encoding="utf-8") as f:
                    self.tasks_cache[difficulty] = json.load(f)
            else:
                self.tasks_cache[difficulty] = []

    def get_task(self, difficulty: str, task_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        tasks = self.tasks_cache.get(difficulty, [])
        if not tasks:
            return None
        
        if task_id:
            for task in tasks:
                if task.get("task_id") == task_id:
                    return task
            return None
        
        return random.choice(tasks)

    def get_all_tasks(self, difficulty: str) -> List[Dict[str, Any]]:
        return self.tasks_cache.get(difficulty, [])

    def list_task_ids(self, difficulty: str) -> List[str]:
        tasks = self.tasks_cache.get(difficulty, [])
        return [task["task_id"] for task in tasks]
