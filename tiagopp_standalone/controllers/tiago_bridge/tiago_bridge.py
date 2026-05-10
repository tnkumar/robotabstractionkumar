"""Webots controller bridge for Tiago++ commands from FastAPI.

Uses a simple file bridge (WEBOTS_COMMAND_FILE) and maps commands into
wheel, torso, head, arm, gripper, and camera actions.
"""

import json
import math
import os
from pathlib import Path
from typing import Dict

from controller import Robot


MAX_WHEEL_SPEED = 7.0
COMMAND_FILE = Path(os.getenv("WEBOTS_COMMAND_FILE", "/tmp/tiagopp_webots_commands.json"))
ARM_RIGHT_JOINTS = [f"arm_right_{idx}_joint" for idx in range(1, 8)]
ARM_LEFT_JOINTS = [f"arm_left_{idx}_joint" for idx in range(1, 8)]

# Inspired by Webots Tiago/Tiago++ examples:
# - tiago_robotiq_grippers.py (torso/arm/gripper motion)
# - tiago++.c (home-like pose and kinematic ranges)
ARM_POSES: Dict[str, Dict[str, float]] = {
    "home": {
        "arm_right_1_joint": -0.43,
        "arm_right_2_joint": -0.77,
        "arm_right_3_joint": 0.0,
        "arm_right_4_joint": 0.96,
        "arm_right_5_joint": 1.41,
        "arm_right_6_joint": 1.2,
        "arm_right_7_joint": 0.0,
        "arm_left_1_joint": 0.74,
        "arm_left_2_joint": -0.95,
        "arm_left_3_joint": 0.06,
        "arm_left_4_joint": 1.12,
        "arm_left_5_joint": 1.45,
        "arm_left_6_joint": 0.0,
        "arm_left_7_joint": 0.0,
    },
    # Static snapshot; real waving uses sinusoidal motion (see tiago++.c hello loop).
    "wave": {
        "arm_right_1_joint": -0.35,
        "arm_right_2_joint": -0.8,
        "arm_right_3_joint": 0.0,
        "arm_right_4_joint": 1.17,
        "arm_right_5_joint": 1.35,
        "arm_right_6_joint": 0.0,
        "arm_right_7_joint": 0.0,
        "arm_left_1_joint": 0.35,
        "arm_left_2_joint": -0.8,
        "arm_left_3_joint": 0.0,
        "arm_left_4_joint": 1.17,
        "arm_left_5_joint": 1.35,
        "arm_left_6_joint": 0.0,
        "arm_left_7_joint": 0.0,
    },
    "carry": {
        "arm_right_1_joint": -0.2,
        "arm_right_2_joint": -0.5,
        "arm_right_3_joint": 0.0,
        "arm_right_4_joint": 0.7,
        "arm_right_5_joint": 1.2,
        "arm_right_6_joint": 0.0,
        "arm_right_7_joint": 0.0,
        "arm_left_1_joint": 0.2,
        "arm_left_2_joint": -0.5,
        "arm_left_3_joint": 0.0,
        "arm_left_4_joint": 0.7,
        "arm_left_5_joint": 1.2,
        "arm_left_6_joint": 0.0,
        "arm_left_7_joint": 0.0,
    },
}


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def collect_devices(robot_instance: Robot) -> dict:
    devices = {}
    for i in range(robot_instance.getNumberOfDevices()):
        device = robot_instance.getDeviceByIndex(i)
        devices[device.getName()] = device
    return devices


robot = Robot()
timestep = int(robot.getBasicTimeStep())
robot_id = robot.getCustomData() or robot.getName()
devices_by_name = collect_devices(robot)

wheel_left = robot.getDevice("wheel_left_joint")
wheel_right = robot.getDevice("wheel_right_joint")
wheel_left.setPosition(float("inf"))
wheel_right.setPosition(float("inf"))
wheel_left.setVelocity(0.0)
wheel_right.setVelocity(0.0)

gripper_left = devices_by_name.get("gripper_left_finger_joint") or devices_by_name.get("front::left finger joint")
gripper_right = devices_by_name.get("gripper_right_finger_joint") or devices_by_name.get("front::right finger joint")
head_yaw = devices_by_name.get("head_1_joint")
head_pitch = devices_by_name.get("head_2_joint")
torso_lift = devices_by_name.get("torso_lift_joint")
rgb_camera = devices_by_name.get("Astra rgb")
depth_camera = devices_by_name.get("Astra depth")
camera_enabled = False

last_seq = 0
active_move_steps = 0
move_left = 0.0
move_right = 0.0

# Sinusoidal "hello" wave — matches Webots tiago++.c main loop pattern.
wave_anim_steps = 0
wave_anim_t0 = 0.0
wave_anim_side = "both"


def motor_set_position_smooth(device, position: float) -> None:
    """Arm motors need non-zero velocity for position changes to execute visibly."""
    if device is None:
        return
    try:
        vmax = device.getMaxVelocity()
        device.setVelocity(max(vmax * 0.5, 0.1))
    except Exception:
        device.setVelocity(1.0)
    device.setPosition(position)


def set_joint_if_present(name: str, position: float) -> None:
    joint = devices_by_name.get(name)
    if joint:
        motor_set_position_smooth(joint, position)


def apply_arm_pose(pose_name: str, side: str = "both") -> None:
    pose = ARM_POSES.get(pose_name, ARM_POSES["home"])
    for joint_name, joint_value in pose.items():
        if side == "left" and joint_name not in ARM_LEFT_JOINTS:
            continue
        if side == "right" and joint_name not in ARM_RIGHT_JOINTS:
            continue
        set_joint_if_present(joint_name, joint_value)


def start_wave_animation(side: str, duration_s: float) -> None:
    global wave_anim_steps, wave_anim_t0, wave_anim_side
    wave_anim_side = side.lower()
    wave_anim_t0 = robot.getTime()
    wave_anim_steps = max(1, int(duration_s * 1000.0 / timestep))


def apply_wave_frame(elapsed: float) -> None:
    """Same joint indices as tiago++.c hello: arm_*_4 and arm_*_6 oscillate."""
    side = wave_anim_side
    # Base offsets from tiago++.c at t=0-ish
    r4 = 0.4 * math.sin(2.0 * elapsed) + 1.17
    r6 = 0.3 * math.sin(5.0 * elapsed)
    l4 = 0.4 * math.sin(2.0 * elapsed) + 1.17
    l6 = 0.3 * math.sin(5.0 * elapsed)

    if side in ("both", "right"):
        motor_set_position_smooth(devices_by_name.get("arm_right_4_joint"), r4)
        motor_set_position_smooth(devices_by_name.get("arm_right_6_joint"), r6)
    if side in ("both", "left"):
        motor_set_position_smooth(devices_by_name.get("arm_left_4_joint"), l4)
        motor_set_position_smooth(devices_by_name.get("arm_left_6_joint"), l6)


def ensure_camera_enabled() -> None:
    global camera_enabled
    if camera_enabled:
        return
    if rgb_camera:
        rgb_camera.enable(timestep)
    if depth_camera:
        depth_camera.enable(timestep)
    camera_enabled = True


print(f"[tiago_bridge] Started for robot_id='{robot_id}', command_file='{COMMAND_FILE}'")

while robot.step(timestep) != -1:
    if COMMAND_FILE.exists():
        try:
            store = json.loads(COMMAND_FILE.read_text())
            command = store.get("commands", {}).get(robot_id)
            if command and int(command.get("seq", 0)) > last_seq:
                last_seq = int(command["seq"])
                capability = command.get("capability")
                payload = command.get("payload", {})
                print(
                    f"[tiago_bridge:{robot_id}] command seq={last_seq} "
                    f"capability={capability} payload={payload}"
                )

                if capability == "move":
                    linear = float(payload.get("linear", payload.get("speed", 0.0)))
                    angular = float(payload.get("angular", 0.0))
                    move_left = clamp(linear - angular, -1.0, 1.0) * MAX_WHEEL_SPEED
                    move_right = clamp(linear + angular, -1.0, 1.0) * MAX_WHEEL_SPEED
                    duration_s = float(payload.get("duration", 1.0))
                    active_move_steps = max(1, int((duration_s * 1000.0) / timestep))
                elif capability == "stop":
                    active_move_steps = 0
                    move_left = 0.0
                    move_right = 0.0
                elif capability == "head":
                    yaw = float(payload.get("yaw", 0.0))
                    pitch = float(payload.get("pitch", -0.6))
                    if head_yaw:
                        head_yaw.setPosition(yaw)
                    if head_pitch:
                        head_pitch.setPosition(pitch)
                elif capability == "torso":
                    height = clamp(float(payload.get("height", 0.12)), 0.0, 0.35)
                    if torso_lift:
                        torso_lift.setPosition(height)
                elif capability == "arm_pose":
                    pose_name = str(payload.get("pose", "home"))
                    side = str(payload.get("side", "both")).lower()
                    if pose_name == "wave":
                        # Raise arms into wave-ready posture, then oscillate (tiago++.c style).
                        apply_arm_pose("wave", side)
                        duration = float(payload.get("duration", 6.0))
                        start_wave_animation(side, duration)
                    else:
                        apply_arm_pose(pose_name, side)
                elif capability == "grip":
                    closed = bool(payload.get("closed", True))
                    target = 0.0 if closed else float(payload.get("open_position", 0.04))
                    if gripper_left:
                        gripper_left.setPosition(target)
                    if gripper_right:
                        gripper_right.setPosition(target)
                elif capability == "speak":
                    text = str(payload.get("text", "Hello from Tiago++"))
                    print(f"[tiago_bridge:{robot_id}] speak -> {text}")
                elif capability == "camera":
                    ensure_camera_enabled()
                    rgb_info = ""
                    depth_info = ""
                    if rgb_camera:
                        rgb_info = f"rgb={rgb_camera.getWidth()}x{rgb_camera.getHeight()}"
                    if depth_camera:
                        depth_info = f" depth={depth_camera.getWidth()}x{depth_camera.getHeight()}"
                    print(f"[tiago_bridge:{robot_id}] camera snapshot t={robot.getTime():.2f}s {rgb_info}{depth_info}")
        except Exception as exc:
            print(f"[tiago_bridge:{robot_id}] command read error: {exc}")

    if wave_anim_steps > 0:
        apply_wave_frame(robot.getTime() - wave_anim_t0)
        wave_anim_steps -= 1

    if active_move_steps > 0:
        wheel_left.setVelocity(move_left)
        wheel_right.setVelocity(move_right)
        active_move_steps -= 1
    else:
        wheel_left.setVelocity(0.0)
        wheel_right.setVelocity(0.0)
