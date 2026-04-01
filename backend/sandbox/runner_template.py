from models.test_case import TestCase


RUNNER_TEMPLATE = '''import asyncio
import json
import sys
import os
from playwright.async_api import async_playwright, expect as _orig_expect

SCREENSHOT_DIR = {screenshot_dir!r}
TEST_ID = {test_id!r}

os.makedirs(SCREENSHOT_DIR, exist_ok=True)


class _SL:
    """SmartLocator：让 Locator 支持直接调用，且 click/fill 默认 force=True"""
    __slots__ = ('_l',)

    def __init__(self, l):
        object.__setattr__(self, '_l', l)

    def __call__(self, v='', **kw):
        l = object.__getattribute__(self, '_l')
        if v:
            return l.fill(v, force=True)
        return l.click(force=True)

    def click(self, **kw):
        kw.setdefault('force', True)
        return object.__getattribute__(self, '_l').click(**kw)

    def fill(self, v, **kw):
        kw.setdefault('force', True)
        return object.__getattribute__(self, '_l').fill(v, **kw)

    def locator(self, *a, **kw):
        return _SL(object.__getattribute__(self, '_l').locator(*a, **kw))

    def __getattr__(self, n):
        return getattr(object.__getattribute__(self, '_l'), n)


class _SP:
    """SmartPage：page.locator() 返回 SmartLocator"""
    __slots__ = ('_p',)

    def __init__(self, p):
        object.__setattr__(self, '_p', p)

    def locator(self, *a, **kw):
        return _SL(object.__getattribute__(self, '_p').locator(*a, **kw))

    def __getattr__(self, n):
        return getattr(object.__getattribute__(self, '_p'), n)


def expect(loc):
    """兼容 SmartLocator，且所有断言默认 timeout=15000ms"""
    real = object.__getattribute__(loc, '_l') if isinstance(loc, _SL) else loc
    assertions = _orig_expect(real)

    class _A:
        def __getattr__(self, name):
            orig = getattr(assertions, name)
            if callable(orig):
                def _with_timeout(*a, **kw):
                    kw.setdefault('timeout', 15000)
                    return orig(*a, **kw)
                return _with_timeout
            return orig

    return _A()


{user_test_function}

async def main():
    result = {{"test_id": TEST_ID, "status": "passed", "error": None, "screenshot_path": None}}
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu",
                "--disable-blink-features=AutomationControlled",
            ]
        )
        context = await browser.new_context(
            viewport={{"width": 1280, "height": 720}},
            ignore_https_errors=True,
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
        )
        await context.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', {{get: () => undefined}})"
        )
        # 每 300ms 强制恢复被反爬机制隐藏的输入框（含 display:none）
        await context.add_init_script(
            "(function(){{"
            "function fix(){{"
            "document.querySelectorAll('input,textarea').forEach(function(el){{"
            "el.style.setProperty('visibility','visible','important');"
            "el.style.setProperty('opacity','1','important');"
            "el.style.setProperty('pointer-events','auto','important');"
            "if(getComputedStyle(el).display==='none'){{"
            "el.style.setProperty('display','block','important');"
            "}}}});}}"
            "setInterval(fix,300);"
            "document.addEventListener('DOMContentLoaded',fix);"
            "}})()"
        )
        page = await context.new_page()
        page.set_default_timeout(15000)
        smart_page = _SP(page)

        try:
            print(json.dumps({{"event": "log", "level": "info", "text": "开始执行测试: {test_name}"}}), flush=True)
            await {test_func_name}(smart_page)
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
    match = re.search(r"async def (test_\w+)", test_case.full_code)
    func_name = match.group(1) if match else "test_main"

    return RUNNER_TEMPLATE.format(
        screenshot_dir=screenshot_dir,
        test_id=test_case.test_id,
        test_name=test_case.name,
        user_test_function=test_case.full_code,
        test_func_name=func_name,
    )
