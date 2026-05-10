# Tiago++ Control Starter

This project provides a simple full-stack control starter for Tiago++ robots:

- React frontend UI for issuing robot commands
- FastAPI backend API for robot capabilities
- Built-in support for two robots: `tiago_1` and `tiago_2`
- Webots bridge controller that applies backend commands to robots in simulation
- One launcher script to run frontend, backend, and Webots

## Project Structure

- `frontend/`: React + Vite app
- `backend/`: FastAPI API
- `../controllers/tiago_bridge/`: Webots robot controller
- `../worlds/two_tiagopp_api.wbt`: two-robot Webots world
- `start_all.sh`: starts all services

## Prerequisites

- Python 3
- npm (Node.js)

## Quick Start

```bash
cd tiagopp_standalone/tiagopp_standalone
chmod +x start_all.sh
./start_all.sh
```

What this does:

1. Creates a Python virtual environment in `backend/.venv` (if missing)
2. Installs backend dependencies
3. Installs frontend dependencies
4. Starts backend on `http://127.0.0.1:8000`
5. Starts frontend on `http://127.0.0.1:5173`
6. Starts Webots with `../worlds/two_tiagopp_api.wbt` (if `webots` is installed and `APP_CMD` not provided)
7. Opens the frontend URL in your browser (macOS)

## Start Frontend + Backend + Webots/Application

By default, if the `webots` command exists, `start_all.sh` launches:

```bash
webots ../worlds/two_tiagopp_api.wbt
```

If you want a custom application command, pass it via `APP_CMD`:

```bash
APP_CMD="webots /path/to/world.wbt" ./start_all.sh
```

Another example:

```bash
APP_CMD="python3 app.py" ./start_all.sh
```

If `APP_CMD` is not provided, the script auto-launches Webots when available; otherwise it runs frontend/backend only.

## How frontend/backend control Webots

- Backend writes commands to `WEBOTS_COMMAND_FILE` (default: `/tmp/tiagopp_webots_commands.json`)
- Each Tiago++ in the world runs `tiago_bridge` controller
- Each robot reads only its own command stream based on `customData`:
  - `tiago_1`
  - `tiago_2`

## API Endpoints

- `GET /api/health` - service health check
- `GET /api/capabilities` - list supported capabilities
- `GET /api/robots` - list available robots
- `POST /api/robots/{robot_id}/command` - send a command to a robot

Supported capabilities:
- `move`
- `stop`
- `head`
- `torso`
- `arm_pose`
- `grip`
- `speak`
- `camera`

### Example command request

```json
{
  "capability": "move",
  "payload": {
    "linear": 0.4,
    "angular": 0.0,
    "duration": 1.0
  }
}
```

`move` payload supports:
- `linear`: forward/backward [-1.0, 1.0]
- `angular`: turning [-1.0, 1.0]
- `duration`: seconds to apply command

`grip` payload example:

```json
{
  "capability": "grip",
  "payload": {
    "closed": true
  }
}
```

## Controller references used

Capabilities were expanded using Tiago Webots controller patterns from:
- [Cyberbotics `tiago_robotiq_grippers.py`](https://raw.githubusercontent.com/cyberbotics/webots/master/projects/robots/pal_robotics/tiago/controllers/tiago_robotiq_grippers/tiago_robotiq_grippers.py)
- [p-georgiadis `final_controller.py`](https://raw.githubusercontent.com/p-georgiadis/Tiago-Robot-Controller/main/final_controller.py)
