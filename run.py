"""One-command local runner for Yubi Track 1: python run.py"""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
IS_WINDOWS = os.name == "nt"
PYTHON = VENV / ("Scripts/python.exe" if IS_WINDOWS else "bin/python")
PORT = int(os.environ.get("PORT", "8000"))
BASE_URL = f"http://127.0.0.1:{PORT}"


def run(command: list[str], *, cwd: Path = ROOT) -> None:
    print("+", " ".join(command), flush=True)
    subprocess.run(command, cwd=cwd, check=True)


def json_request(url: str, payload: dict | None = None) -> object:
    data = json.dumps(payload).encode() if payload is not None else None
    request = Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST" if data else "GET")
    with urlopen(request, timeout=5) as response:
        return json.load(response)


def main() -> int:
    setup_started = time.monotonic()
    if shutil.which("pnpm") is None:
        print("pnpm is required. Install Node.js and pnpm 11.25.0, then rerun python run.py.", file=sys.stderr)
        return 2
    if sys.version_info < (3, 12):
        print("Python 3.12 or newer is required.", file=sys.stderr)
        return 2

    if not PYTHON.exists():
        run([sys.executable, "-m", "venv", str(VENV)])
    run(["pnpm", "install", "--frozen-lockfile"])
    run([str(PYTHON), "-m", "pip", "install", "--disable-pip-version-check", "-r", "backend/requirements.txt"])
    run(["pnpm", "build"])

    command = [str(PYTHON), "-m", "uvicorn", "app.main:app", "--app-dir", "backend", "--host", "127.0.0.1", "--port", str(PORT)]
    process = subprocess.Popen(command, cwd=ROOT)
    try:
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError(f"API exited early with code {process.returncode}")
            try:
                health = json_request(f"{BASE_URL}/api/health")
                if isinstance(health, dict) and health.get("status") == "ok":
                    break
            except (URLError, TimeoutError, OSError):
                time.sleep(0.5)
        else:
            raise RuntimeError("API did not become healthy within 30 seconds")

        with urlopen(f"{BASE_URL}/", timeout=5) as response:
            html = response.read().decode("utf-8", errors="replace")
            if response.status != 200 or "<div id=\"root\"></div>" not in html:
                raise RuntimeError("Built frontend did not load at the application root")

        examples = json_request(f"{BASE_URL}/api/examples")
        if not isinstance(examples, list) or not examples:
            raise RuntimeError("API did not return sample evaluation terms")
        sample = examples[0]
        payload = {
            "face_value": sample["face_value"],
            "annual_coupon_rate_pct": sample["annual_coupon_rate_pct"],
            "valuation_date": time.strftime("%Y-%m-%d"),
            "maturity_date": sample["maturity_date"],
            "yield_rate_pct": sample["yield_rate_pct"],
            "frequency": sample["frequency"],
            "day_count": sample["day_count"],
        }
        price = json_request(f"{BASE_URL}/api/price", payload)
        if not isinstance(price, dict) or "clean_price" not in price or "dirty_price" not in price:
            raise RuntimeError("Sample pricing smoke test returned an invalid response")
        print(f"\nSample smoke test passed: clean={price['clean_price']:.4f}, dirty={price['dirty_price']:.4f}")
        print(f"Build-to-smoke startup: {time.monotonic() - setup_started:.1f} seconds")
        print(f"App ready at {BASE_URL} — press Ctrl+C to stop.\n")
        process.wait()
        return 0
    except KeyboardInterrupt:
        return 0
    except Exception as exc:
        print(f"Startup failed: {exc}", file=sys.stderr)
        return 1
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()


if __name__ == "__main__":
    raise SystemExit(main())
