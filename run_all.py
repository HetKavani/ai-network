"""
Single-command launcher for the entire A2A Agent Network.
Starts all backend specialist agents, the registry, orchestrator, and the frontend dashboard.

Usage:
    python run_all.py
"""

import sys
import os
import subprocess
import time
import signal
from pathlib import Path

# Fix terminal UTF-8 encoding on Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR / "frontend"

SERVICES = [
    {
        "name": "Dynamic Agent Registry (Port 8003)",
        "cmd": [sys.executable, "-m", "uvicorn", "registry_service.main:app", "--host", "127.0.0.1", "--port", "8003"],
        "cwd": BASE_DIR,
    },
    {
        "name": "Paper Search Agent (Port 8000)",
        "cmd": [sys.executable, "-m", "uvicorn", "src.main:app", "--host", "127.0.0.1", "--port", "8000"],
        "cwd": BASE_DIR,
    },
    {
        "name": "Coding Specialist Agent (Port 8002)",
        "cmd": [sys.executable, "-m", "uvicorn", "coding_agent.main:app", "--host", "127.0.0.1", "--port", "8002"],
        "cwd": BASE_DIR,
    },
    {
        "name": "Weather Specialist Agent (Port 8004)",
        "cmd": [sys.executable, "-m", "uvicorn", "weather_agent.main:app", "--host", "127.0.0.1", "--port", "8004"],
        "cwd": BASE_DIR,
    },
    {
        "name": "Personal Orchestrator (Port 8001)",
        "cmd": [sys.executable, "-m", "uvicorn", "orchestrator.main:app", "--host", "127.0.0.1", "--port", "8001"],
        "cwd": BASE_DIR,
    },
    {
        "name": "Frontend UI (Port 5173)",
        "cmd": ["npm.cmd" if os.name == "nt" else "npm", "run", "dev"],
        "cwd": FRONTEND_DIR,
    },
]


def main():
    print("=" * 80)
    print(" 🚀 Launching A2A Agent Network & AI Chat Dashboard")
    print("=" * 80)

    processes = {}
    is_shutting_down = False

    def cleanup(signum=None, frame=None):
        nonlocal is_shutting_down
        if is_shutting_down:
            return
        is_shutting_down = True
        print("\n\n🛑 Shutting down all services...")
        for name, proc in reversed(list(processes.items())):
            try:
                print(f"Stopping {name} (PID: {proc.pid})...")
                proc.terminate()
            except Exception:
                pass
        time.sleep(1)
        for name, proc in reversed(list(processes.items())):
            try:
                proc.kill()
            except Exception:
                pass
        print("✅ All services stopped.")
        sys.exit(0)

    signal.signal(signal.SIGINT, cleanup)
    signal.signal(signal.SIGTERM, cleanup)

    for service in SERVICES:
        name = service["name"]
        cmd = service["cmd"]
        cwd = service["cwd"]
        print(f"▶ Starting {name}...")
        try:
            proc = subprocess.Popen(
                cmd,
                cwd=str(cwd),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            processes[name] = proc
            time.sleep(1.0)
        except Exception as exc:
            print(f"❌ Failed to start {name}: {exc}")

    print("\n" + "=" * 80)
    print(" 🎉 All services launched successfully!")
    print("=" * 80)
    print("  💻 Dashboard UI       : http://localhost:5173")
    print("  🧠 Orchestrator Agent : http://127.0.0.1:8001")
    print("  🏛️ Dynamic Registry   : http://127.0.0.1:8003")
    print("  📄 Paper Search Agent : http://127.0.0.1:8000")
    print("  💻 Coding Agent       : http://127.0.0.1:8002")
    print("  🌤️ Weather Agent      : http://127.0.0.1:8004")
    print("=" * 80)
    print("Press Ctrl+C to stop all services.\n")

    reported_exits = set()

    try:
        while not is_shutting_down:
            time.sleep(1.5)
            for name, proc in list(processes.items()):
                ret = proc.poll()
                if ret is not None and name not in reported_exits:
                    reported_exits.add(name)
                    # Don't show noisy warnings if standard exit
                    if ret not in [0, 1, 15, -1, 4294967295]:
                        print(f"ℹ️ Notice: {name} completed (code {ret})")
                    else:
                        print(f"ℹ️ {name} has stopped.")
    except KeyboardInterrupt:
        cleanup()


if __name__ == "__main__":
    main()
