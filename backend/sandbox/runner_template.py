from models.test_case import TestCase


RUNNER_TEMPLATE = '''import asyncio
import json
import sys
import os
from playwright.async_api import async_playwright, expect

SCREENSHOT_DIR = {screenshot_dir!r}
TEST_ID = {test_id!r}

os.makedirs(SCREENSHOT_DIR, exist_ok=True)

{user_test_function}

async def main():
    result = {{"test_id": TEST_ID, "status": "passed", "error": None, "screenshot_path": None}}
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"]
        )
        context = await browser.new_context(
            viewport={{"width": 1280, "height": 720}},
            ignore_https_errors=True
        )
        page = await context.new_page()
        page.set_default_timeout(10000)

        try:
            print(json.dumps({{"event": "log", "level": "info", "text": "开始执行测试: {test_name}"}}), flush=True)
            await {test_func_name}(page)
            screenshot_path = os.path.join(SCREENSHOT_DIR, f"{test_id}-final.png")
            await page.screenshot(path=screenshot_path, full_page=True)
            result["screenshot_path"] = screenshot_path
            print(json.dumps({{"event": "screenshot", "path": screenshot_path}}), flush=True)
            print(json.dumps({{"event": "log", "level": "info", "text": "测试通过"}}), flush=True)
        except Exception as e:
            result["status"] = "failed"
            result["error"] = str(e)
            print(json.dumps({{"event": "log", "level": "error", "text": f"测试失败: {{e}}"}}), flush=True)
            try:
                screenshot_path = os.path.join(SCREENSHOT_DIR, f"{test_id}-error.png")
                await page.screenshot(path=screenshot_path)
                result["screenshot_path"] = screenshot_path
            except Exception:
                pass
        finally:
            await browser.close()

    print(json.dumps({{"event": "result", **result}}), flush=True)
    sys.exit(0 if result["status"] == "passed" else 1)

asyncio.run(main())
'''


def build_runner_script(test_case: TestCase, screenshot_dir: str) -> str:
    import re
    # 从 full_code 中提取函数名
    match = re.search(r"async def (test_\w+)", test_case.full_code)
    func_name = match.group(1) if match else "test_main"

    return RUNNER_TEMPLATE.format(
        screenshot_dir=screenshot_dir,
        test_id=test_case.test_id,
        test_name=test_case.name,
        user_test_function=test_case.full_code,
        test_func_name=func_name,
    )
