#!/usr/bin/env python3
"""Unified launcher — starts FastAPI backend and Streamlit frontend."""
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).parent


def _free_port(port: int) -> None:
    """Kill any process holding the given port."""
    import signal
    result = subprocess.run(["lsof", "-ti", f":{port}"], capture_output=True, text=True)
    pids = result.stdout.strip().split()
    for pid in pids:
        try:
            os.kill(int(pid), signal.SIGKILL)
            print(f"  ⚠️  Killed stale process {pid} on port {port}")
        except ProcessLookupError:
            pass


def run_backend(port: int = 8000):
    env = {**os.environ, "PYTHONPATH": str(ROOT)}
    return subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "backend.api.main:app",
         "--host", "0.0.0.0", "--port", str(port), "--reload"],
        cwd=ROOT,
        env=env,
    )


def run_frontend(port: int = 8501):
    env = {**os.environ, "PYTHONPATH": str(ROOT)}
    return subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "frontend/app.py",
         "--server.port", str(port), "--server.headless", "true"],
        cwd=ROOT,
        env=env,
    )


def run_mcp_server(name: str):
    env = {**os.environ, "PYTHONPATH": str(ROOT)}
    return subprocess.Popen(
        [sys.executable, f"mcp/{name}/server.py"],
        cwd=ROOT,
        env=env,
    )


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Video Scene Understanding Agent")
    parser.add_argument("--backend-only", action="store_true")
    parser.add_argument("--frontend-only", action="store_true")
    parser.add_argument("--mcp", action="store_true", help="Also start MCP servers")
    parser.add_argument("--backend-port", type=int, default=8000)
    parser.add_argument("--frontend-port", type=int, default=8501)
    args = parser.parse_args()

    procs = []

    if not args.frontend_only:
        _free_port(args.backend_port)
        print(f"🚀 Starting FastAPI backend on http://localhost:{args.backend_port}")
        procs.append(run_backend(args.backend_port))
        time.sleep(2)

    if not args.backend_only:
        _free_port(args.frontend_port)
        print(f"🎨 Starting Streamlit frontend on http://localhost:{args.frontend_port}")
        procs.append(run_frontend(args.frontend_port))

    if args.mcp:
        for name in ["video_server", "vision_server", "timeline_server", "memory_server", "report_server"]:
            print(f"🔌 Starting MCP {name}")
            procs.append(run_mcp_server(name))

    print("\n✅ All services started. Press Ctrl+C to stop.\n")
    try:
        for p in procs:
            p.wait()
    except KeyboardInterrupt:
        print("\n🛑 Shutting down...")
        for p in procs:
            p.terminate()
