import React, { useEffect, useMemo, useState } from "react";

const API_HOST = window.location.hostname || "127.0.0.1";
const API_BASE = `http://${API_HOST}:8000/api`;
const QUICK_ACTION_GROUPS = [
  {
    category: "Drive",
    actions: [
      { label: "Emergency Stop", capability: "stop", payload: {} },
      { label: "Move Forward", capability: "move", payload: { linear: 0.5, angular: 0, duration: 1.5 } },
      { label: "Move Forward Fast", capability: "move", payload: { linear: 0.8, angular: 0, duration: 1.0 } },
      { label: "Move Backward", capability: "move", payload: { linear: -0.4, angular: 0, duration: 1.2 } },
      { label: "Move Backward Fast", capability: "move", payload: { linear: -0.7, angular: 0, duration: 0.8 } },
      { label: "Turn Left", capability: "move", payload: { linear: 0, angular: -0.5, duration: 1.0 } },
      { label: "Turn Right", capability: "move", payload: { linear: 0, angular: 0.5, duration: 1.0 } },
      { label: "Spin Left Fast", capability: "move", payload: { linear: 0, angular: -1.0, duration: 0.8 } },
      { label: "Spin Right Fast", capability: "move", payload: { linear: 0, angular: 1.0, duration: 0.8 } },
      { label: "Arc Left", capability: "move", payload: { linear: 0.4, angular: -0.2, duration: 1.4 } },
      { label: "Arc Right", capability: "move", payload: { linear: 0.4, angular: 0.2, duration: 1.4 } },
      { label: "Nudge Forward", capability: "move", payload: { linear: 0.35, angular: 0, duration: 0.35 } },
      { label: "Nudge Backward", capability: "move", payload: { linear: -0.35, angular: 0, duration: 0.35 } },
      { label: "Slow Circle Left", capability: "move", payload: { linear: 0.25, angular: -0.4, duration: 3.0 } },
      { label: "Slow Circle Right", capability: "move", payload: { linear: 0.25, angular: 0.4, duration: 3.0 } },
    ],
  },
  {
    category: "Head",
    actions: [
      { label: "Head Up", capability: "head", payload: { yaw: 0, pitch: -0.2 } },
      { label: "Head Down", capability: "head", payload: { yaw: 0, pitch: -1.0 } },
      { label: "Head Left", capability: "head", payload: { yaw: 0.6, pitch: -0.6 } },
      { label: "Head Far Left", capability: "head", payload: { yaw: 1.1, pitch: -0.6 } },
      { label: "Head Right", capability: "head", payload: { yaw: -0.6, pitch: -0.6 } },
      { label: "Head Far Right", capability: "head", payload: { yaw: -1.1, pitch: -0.6 } },
      { label: "Head Center", capability: "head", payload: { yaw: 0, pitch: -0.6 } },
      { label: "Head Scan Left", capability: "head", payload: { yaw: 0.8, pitch: -0.5 } },
      { label: "Head Scan Right", capability: "head", payload: { yaw: -0.8, pitch: -0.5 } },
    ],
  },
  {
    category: "Torso",
    actions: [
      { label: "Torso Max", capability: "torso", payload: { height: 0.35 } },
      { label: "Raise Torso", capability: "torso", payload: { height: 0.32 } },
      { label: "Torso Mid", capability: "torso", payload: { height: 0.18 } },
      { label: "Lower Torso", capability: "torso", payload: { height: 0.08 } },
      { label: "Torso Min", capability: "torso", payload: { height: 0.0 } },
    ],
  },
  {
    category: "Arm Poses",
    actions: [
      { label: "Arm Home (Both)", capability: "arm_pose", payload: { pose: "home", side: "both" } },
      { label: "Arm Home (Left)", capability: "arm_pose", payload: { pose: "home", side: "left" } },
      { label: "Arm Home (Right)", capability: "arm_pose", payload: { pose: "home", side: "right" } },
      { label: "Arm Wave (Both)", capability: "arm_pose", payload: { pose: "wave", side: "both" } },
      { label: "Arm Wave (Left)", capability: "arm_pose", payload: { pose: "wave", side: "left" } },
      { label: "Arm Wave (Right)", capability: "arm_pose", payload: { pose: "wave", side: "right" } },
      { label: "Arm Carry (Both)", capability: "arm_pose", payload: { pose: "carry", side: "both" } },
      { label: "Arm Carry (Left)", capability: "arm_pose", payload: { pose: "carry", side: "left" } },
      { label: "Arm Carry (Right)", capability: "arm_pose", payload: { pose: "carry", side: "right" } },
    ],
  },
  {
    category: "Grip",
    actions: [
      { label: "Close Grip", capability: "grip", payload: { closed: true } },
      { label: "Open Grip Small", capability: "grip", payload: { closed: false, open_position: 0.02 } },
      { label: "Open Grip", capability: "grip", payload: { closed: false, open_position: 0.04 } },
      { label: "Open Grip Wide", capability: "grip", payload: { closed: false, open_position: 0.05 } },
    ],
  },
  {
    category: "Speak",
    actions: [
      { label: "Speak Hello", capability: "speak", payload: { text: "Hello from the web dashboard" } },
      { label: "Speak Ready", capability: "speak", payload: { text: "Tiago is ready for commands." } },
      { label: "Speak Mission", capability: "speak", payload: { text: "Starting mission sequence." } },
      { label: "Speak Complete", capability: "speak", payload: { text: "Task completed successfully." } },
      { label: "Speak Warning", capability: "speak", payload: { text: "Warning. Obstacle detected." } },
      { label: "Speak Charging", capability: "speak", payload: { text: "Battery low. Returning to charge." } },
    ],
  },
  {
    category: "Camera",
    actions: [
      { label: "Camera Snapshot", capability: "camera", payload: {} },
      { label: "Camera Snapshot RGBD", capability: "camera", payload: { source: "rgbd" } },
      { label: "Camera Snapshot Diagnostic", capability: "camera", payload: { source: "diagnostic" } },
    ],
  },
];

function App() {
  const [robots, setRobots] = useState([]);
  const [capabilities, setCapabilities] = useState([]);
  const [selectedRobot, setSelectedRobot] = useState("");
  const [selectedCapability, setSelectedCapability] = useState("");
  const [payloadText, setPayloadText] = useState('{"speed": 0.4}');
  const [logs, setLogs] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadInitialData() {
      try {
        const [robotRes, capRes] = await Promise.all([
          fetch(`${API_BASE}/robots`),
          fetch(`${API_BASE}/capabilities`),
        ]);

        if (!robotRes.ok || !capRes.ok) {
          throw new Error("Failed to fetch initial robot data");
        }

        const robotJson = await robotRes.json();
        const capJson = await capRes.json();

        setRobots(robotJson.robots || []);
        setCapabilities(capJson.capabilities || []);
      } catch (loadErr) {
        setError(loadErr.message);
      }
    }

    loadInitialData();
  }, []);

  useEffect(() => {
    if (!selectedRobot && robots.length > 0) {
      setSelectedRobot(robots[0].id);
    }
  }, [robots, selectedRobot]);

  useEffect(() => {
    if (!selectedCapability && capabilities.length > 0) {
      setSelectedCapability(capabilities[0]);
    }
  }, [capabilities, selectedCapability]);

  const selectedRobotData = useMemo(
    () => robots.find((r) => r.id === selectedRobot),
    [robots, selectedRobot]
  );

  async function sendCommand() {
    return sendCommandWith(selectedCapability, payloadText);
  }

  async function sendCommandToRobot(robotId, capability, payloadSource) {
    setError("");
    if (!robotId) {
      setError("No robot selected yet.");
      return;
    }
    let payload = {};

    try {
      payload = typeof payloadSource === "string" ? (payloadSource.trim() ? JSON.parse(payloadSource) : {}) : payloadSource;
    } catch (parseErr) {
      setError(`Invalid JSON payload: ${parseErr.message}`);
      return;
    }

    try {
      const res = await fetch(`${API_BASE}/robots/${robotId}/command`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          capability,
          payload,
        }),
      });

      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Command failed");
      }

      setLogs((prev) => [data, ...prev].slice(0, 10));
    } catch (cmdErr) {
      setError(cmdErr.message);
    }
  }

  async function sendCommandWith(capability, payloadSource) {
    return sendCommandToRobot(selectedRobot, capability, payloadSource);
  }

  function triggerQuickAction(action, targetRobotId = selectedRobot) {
    if (targetRobotId) {
      setSelectedRobot(targetRobotId);
    }
    setSelectedCapability(action.capability);
    setPayloadText(JSON.stringify(action.payload, null, 2));
    sendCommandToRobot(targetRobotId, action.capability, action.payload);
  }

  return (
    <main style={{ maxWidth: 860, margin: "2rem auto", fontFamily: "Arial, sans-serif" }}>
      <h1>Tiago++ Controller</h1>
      <p>Control two Tiago++ robots via FastAPI.</p>

      {error ? <p style={{ color: "crimson" }}>{error}</p> : null}

      <section style={{ border: "1px solid #ddd", padding: 16, borderRadius: 8 }}>
        <h2>Command Console</h2>
        <p style={{ marginTop: 0 }}>
          Quick actions below are based on common Webots Tiago controller patterns (move, head, torso, arm pose, grip, camera, speak).
        </p>

        <div style={{ marginBottom: 16, padding: 10, border: "1px dashed #ccc", borderRadius: 8 }}>
          <strong>Quick Action Targets:</strong>{" "}
          <span>use action buttons for selected robot, or send directly to specific robot.</span>
        </div>

        <div style={{ display: "grid", gap: 12, marginBottom: 16 }}>
          {QUICK_ACTION_GROUPS.map((group) => (
            <div key={group.category} style={{ border: "1px solid #eee", borderRadius: 8, padding: 10 }}>
              <h3 style={{ marginTop: 0 }}>{group.category}</h3>
              <div style={{ display: "grid", gap: 8 }}>
                {group.actions.map((action) => (
                  <div
                    key={`${group.category}-${action.label}`}
                    style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}
                  >
                    <button onClick={() => triggerQuickAction(action)} type="button">
                      {action.label}
                    </button>
                    <button onClick={() => triggerQuickAction(action, "tiago_1")} type="button">
                      Send to Tiago 1
                    </button>
                    <button onClick={() => triggerQuickAction(action, "tiago_2")} type="button">
                      Send to Tiago 2
                    </button>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>

        <label htmlFor="robotSelect">Robot</label>
        <select
          id="robotSelect"
          value={selectedRobot}
          onChange={(e) => setSelectedRobot(e.target.value)}
          style={{ display: "block", marginBottom: 12, width: "100%" }}
        >
          {robots.map((r) => (
            <option key={r.id} value={r.id}>
              {r.name} ({r.id})
            </option>
          ))}
        </select>

        <label htmlFor="capabilitySelect">Capability</label>
        <select
          id="capabilitySelect"
          value={selectedCapability}
          onChange={(e) => setSelectedCapability(e.target.value)}
          style={{ display: "block", marginBottom: 12, width: "100%" }}
        >
          {capabilities.map((cap) => (
            <option key={cap} value={cap}>
              {cap}
            </option>
          ))}
        </select>

        <label htmlFor="payloadInput">Payload (JSON)</label>
        <textarea
          id="payloadInput"
          rows={6}
          value={payloadText}
          onChange={(e) => setPayloadText(e.target.value)}
          style={{ display: "block", marginBottom: 12, width: "100%" }}
        />

        <button onClick={sendCommand} type="button">
          Send Command
        </button>
      </section>

      <section style={{ marginTop: 20 }}>
        <h2>Selected Robot State</h2>
        <pre>{JSON.stringify(selectedRobotData, null, 2)}</pre>
      </section>

      <section style={{ marginTop: 20 }}>
        <h2>Recent Commands</h2>
        <pre>{JSON.stringify(logs, null, 2)}</pre>
      </section>
    </main>
  );
}

export default App;
