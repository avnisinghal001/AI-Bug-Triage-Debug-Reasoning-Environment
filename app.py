from typing import Optional

from fastapi import Body, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from src.models import (
    ResetRequest, ResetResponse, StateResponse,
    StepRequest, StepResponse, HealthResponse
)
from src.env import BugTriageEnv
from src.task_loader import TaskLoader
import os
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(
    title="AI Bug Triage Environment",
    description="OpenEnv-compatible environment for AI bug triage and debugging",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

task_loader = TaskLoader(tasks_dir="tasks")
env = BugTriageEnv(task_loader)


@app.get("/", response_model=HealthResponse)
async def root():
    return HealthResponse(
        status="healthy",
        service="AI Bug Triage Environment",
        version="1.0.0"
    )


@app.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse(
        status="healthy",
        service="AI Bug Triage Environment",
        version="1.0.0"
    )


@app.post("/reset", response_model=ResetResponse)
async def reset(request: Optional[ResetRequest] = Body(default=None)):
    try:
        request = request or ResetRequest()
        result = env.reset(
            difficulty=request.difficulty.value,
            task_id=request.task_id
        )
        return ResetResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")


@app.get("/state/{episode_id}", response_model=StateResponse)
async def state(episode_id: str):
    try:
        return env.state(episode_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")


@app.post("/step", response_model=StepResponse)
async def step(request: StepRequest):
    try:
        return env.step(request.episode_id, request.action)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "7860"))
    uvicorn.run(app, host="0.0.0.0", port=port)
