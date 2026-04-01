import asyncio
import json
import os
import subprocess
import sys
import tempfile
import time
from typing import Callable, List

from models.task import TestResult
from models.test_case import TestCase
from sandbox.runner_template import build_runner_script
from utils.sanitize import validate_generated_code

SCREENSHOT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "sandbox", "screenshots")


async def execute_tests(
    test_cases: List[TestCase],
    task_id: str,
    ws_callback: Callable,
    screenshot_dir: str = SCREENSHOT_DIR,
) -> List[TestResult]:
    os.makedirs(screenshot_dir, exist_ok=True)
    results = []

    for i, tc in enumerate(test_cases):
        await ws_callback({
            "type": "test_start",
            "test_id": tc.test_id,
            "test_name": tc.name,
            "index": i + 1,
            "total": len(test_cases),
        })
        await ws_callback({"type": "log", "level": "info", "text": f"[{i+1}/{len(test_cases)}] 执行: {tc.name}"})

        result = await asyncio.to_thread(_run_single_sync, tc, screenshot_dir)

        for line in result.log_lines:
            await ws_callback({"type": "log", "level": "info", "text": line})

        results.append(result)

        await ws_callback({
            "type": "test_end",
            "test_id": tc.test_id,
            "status": result.status,
            "duration_ms": result.duration_ms,
            "error": result.error_message,
        })

        if result.screenshot_path:
            filename = os.path.basename(result.screenshot_path)
            await ws_callback({
                "type": "screenshot",
                "test_id": tc.test_id,
                "url": f"/api/screenshots/{filename}",
            })

    return results


def _run_single_sync(tc: TestCase, screenshot_dir: str) -> TestResult:
    start = time.time()
    logs: List[str] = []

    ok, msg = validate_generated_code(tc.full_code)
    if not ok:
        return TestResult(
            test_id=tc.test_id,
            test_name=tc.name,
            status="error",
            duration_ms=0,
            error_message=f"Security check failed: {msg}",
            log_lines=[msg],
        )

    script = build_runner_script(tc, screenshot_dir)
    tmp_dir = tempfile.gettempdir()
    script_path = os.path.join(tmp_dir, f"testsprite_{tc.test_id}.py")

    try:
        with open(script_path, "w", encoding="utf-8") as f:
            f.write(script)

        kwargs = {}
        if sys.platform == "win32":
            kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW

        proc = subprocess.run(
            [sys.executable, "-u", script_path],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            env={**os.environ, "PYTHONUNBUFFERED": "1"},
            **kwargs,
        )

        screenshot_path = None
        output = proc.stdout + proc.stderr

        for line in output.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
                if event.get("event") == "screenshot":
                    screenshot_path = event.get("path")
                elif event.get("event") == "log":
                    logs.append(event.get("text", line))
                elif event.get("event") == "result":
                    pass
            except json.JSONDecodeError:
                logs.append(line)

        duration_ms = int((time.time() - start) * 1000)
        status = "passed" if proc.returncode == 0 else "failed"
        error_msg = None
        if proc.returncode != 0 and not logs:
            error_msg = proc.stderr[:500] if proc.stderr else "Unknown error"

        return TestResult(
            test_id=tc.test_id,
            test_name=tc.name,
            status=status,
            duration_ms=duration_ms,
            error_message=error_msg,
            screenshot_path=screenshot_path,
            log_lines=logs,
        )

    except subprocess.TimeoutExpired:
        duration_ms = int((time.time() - start) * 1000)
        return TestResult(
            test_id=tc.test_id,
            test_name=tc.name,
            status="timeout",
            duration_ms=duration_ms,
            error_message="Exceeded 60s timeout",
            log_lines=logs,
        )
    finally:
        try:
            os.unlink(script_path)
        except OSError:
            pass
