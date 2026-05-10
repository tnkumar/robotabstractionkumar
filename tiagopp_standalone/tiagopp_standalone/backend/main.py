from datetime import datetime, timezone
import json
import os
from pathlib import Path
from typing import Any, Dict, List

from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field


app = FastAPI(title="Tiago++ Control API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

CAPABILITIES = [
    "move",
    "stop",
    "head",
    "torso",
    "arm_pose",
    "grip",
    "speak",
    "camera",
]
COMMAND_FILE = Path(
    os.getenv(
        "WEBOTS_COMMAND_FILE",
        "/tmp/tiagopp_webots_commands.json",
    )
)

ROBOTS: Dict[str, Dict[str, Any]] = {
    "tiago_1": {
        "id": "tiago_1",
        "name": "Tiago++ Alpha",
        "status": "idle",
        "last_command": None,
    },
    "tiago_2": {
        "id": "tiago_2",
        "name": "Tiago++ Beta",
        "status": "idle",
        "last_command": None,
    },
}


class CommandRequest(BaseModel):
    capability: str = Field(..., description="Capability to execute on the robot")
    payload: Dict[str, Any] = Field(default_factory=dict)


class CommandResponse(BaseModel):
    robot_id: str
    accepted: bool
    capability: str
    payload: Dict[str, Any]
    timestamp: str


def _ensure_command_store() -> None:
    if COMMAND_FILE.exists():
        return
    COMMAND_FILE.parent.mkdir(parents=True, exist_ok=True)
    COMMAND_FILE.write_text(json.dumps({"version": 1, "commands": {}}, indent=2))


def _write_robot_command(robot_id: str, command: CommandRequest, timestamp: str) -> None:
    _ensure_command_store()
    try:
        store = json.loads(COMMAND_FILE.read_text())
    except json.JSONDecodeError:
        store = {"version": 1, "commands": {}}

    commands = store.setdefault("commands", {})
    previous_seq = int(commands.get(robot_id, {}).get("seq", 0))
    commands[robot_id] = {
        "seq": previous_seq + 1,
        "capability": command.capability,
        "payload": command.payload,
        "timestamp": timestamp,
    }
    COMMAND_FILE.write_text(json.dumps(store, indent=2))


@app.get("/api/health")
def health() -> Dict[str, str]:
    _ensure_command_store()
    return {"status": "ok"}


@app.get("/")
def root() -> Dict[str, str]:
    return {
        "service": "Tiago++ Control API",
        "health": "/api/health",
        "docs": "/docs",
    }


@app.get("/favicon.ico")
@app.get("/apple-touch-icon.png")
@app.get("/apple-touch-icon-precomposed.png")
def browser_icons() -> Response:
    # Browsers request these automatically; return empty success to avoid noisy 404 logs.
    return Response(status_code=204)


@app.get("/api/capabilities")
def list_capabilities() -> Dict[str, List[str]]:
    return {"capabilities": CAPABILITIES}


@app.get("/api/robots")
def list_robots() -> Dict[str, List[Dict[str, Any]]]:
    return {"robots": list(ROBOTS.values())}


@app.post("/api/robots/{robot_id}/command", response_model=CommandResponse)
def send_command(robot_id: str, command: CommandRequest) -> CommandResponse:
    robot = ROBOTS.get(robot_id)
    if not robot:
        raise HTTPException(status_code=404, detail=f"Robot '{robot_id}' not found")

    if command.capability not in CAPABILITIES:
        raise HTTPException(
            status_code=400,
            detail=f"Capability '{command.capability}' is unsupported",
        )

    timestamp = datetime.now(timezone.utc).isoformat()
    robot["status"] = "busy"
    robot["last_command"] = {
        "capability": command.capability,
        "payload": command.payload,
        "timestamp": timestamp,
    }
    _write_robot_command(robot_id, command, timestamp)
    robot["status"] = "idle"

    return CommandResponse(
        robot_id=robot_id,
        accepted=True,
        capability=command.capability,
        payload=command.payload,
        timestamp=timestamp,
    )
