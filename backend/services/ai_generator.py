import json
from typing import List

from openai import AsyncOpenAI

from config import settings
from models.page_analysis import PageAnalysis
from models.test_case import TestCase, TestStep

SYSTEM_PROMPT = """You are an expert QA automation engineer specializing in Playwright for Python.
Your task is to generate comprehensive, executable Playwright test cases based on a structured analysis of a web page's DOM elements.

## Output Requirements
- Output ONLY a valid JSON array of test case objects. No markdown, no explanation, no code fences.
- Each test case must have this exact structure:
  {
    "test_id": "tc-<3 digit number>",
    "name": "<descriptive test name in Chinese>",
    "category": "<smoke|functional|edge_case>",
    "priority": <1|2|3>,
    "description": "<what this test verifies in Chinese>",
    "steps": [{"description": "<step in Chinese>", "code_line": "<single python statement>"}],
    "full_code": "<complete async Python function as a single string>",
    "estimated_duration_s": <integer seconds>
  }

## Code Requirements
- Use Python async/await syntax with playwright.async_api
- The function signature must be: async def test_<snake_case_name>(page):
- Use page.locator() for element selection
- Always start with await page.goto(url, wait_until='domcontentloaded')
- Use expect(locator).to_be_visible() for assertions (import expect from playwright.async_api)
- Add meaningful waits: await page.wait_for_load_state('networkidle') after navigation
- Selector priority: data-testid > aria-label > name attribute > id > CSS selector
- Do NOT import anything inside the function (imports are handled externally)
- Keep each function self-contained and independent

## Test Categories
1. smoke (priority 1): 1-2 tests — page loads, title check, key elements visible
2. functional (priority 2): Tests for each form submission flow found
3. edge_case (priority 3): Empty form submission, boundary conditions

Generate 3-6 tests total. Output the JSON array only."""


def _build_user_prompt(analysis: PageAnalysis) -> str:
    forms_data = []
    for f in analysis.forms:
        forms_data.append({
            "form_id": f.form_id,
            "action": f.action,
            "method": f.method,
            "fields": [
                {"tag": el.tag, "name": el.name, "placeholder": el.placeholder,
                 "selector": el.selector, "aria_label": el.aria_label}
                for el in f.fields
            ],
            "submit_buttons": [
                {"text": el.text, "selector": el.selector}
                for el in f.submit_buttons
            ],
        })

    buttons_data = [
        {"text": el.text, "selector": el.selector}
        for el in analysis.buttons[:10]
    ]
    links_data = [
        {"text": el.text, "href": el.href, "selector": el.selector}
        for el in analysis.links[:8]
    ]

    return f"""Analyze this web page and generate Playwright tests:

## Target URL
{analysis.url}

## Page Title
{analysis.title}

## Page Description
{analysis.meta_description or "Not available"}

## Forms Found ({len(analysis.forms)} total)
{json.dumps(forms_data, ensure_ascii=False, indent=2)}

## Standalone Buttons ({len(analysis.buttons)} total)
{json.dumps(buttons_data, ensure_ascii=False, indent=2)}

## Navigation Links ({len(analysis.links)} total)
{json.dumps(links_data, ensure_ascii=False, indent=2)}

## Instructions
- Use {analysis.url!r} as the base URL for page.goto()
- For login/register forms: test normal flow with placeholder values, and test empty submission
- For search forms: use keyword "test"
- Use the exact selectors provided above
- Set all timeouts to 10000ms

Generate the JSON array of test cases now:"""


def _fix_json_string(s: str) -> str:
    """修复 JSON 字符串中未转义的换行符和控制字符"""
    result = []
    in_string = False
    escape_next = False
    for char in s:
        if escape_next:
            result.append(char)
            escape_next = False
        elif char == '\\':
            result.append(char)
            escape_next = True
        elif char == '"':
            result.append(char)
            in_string = not in_string
        elif in_string and char == '\n':
            result.append('\\n')
        elif in_string and char == '\r':
            result.append('\\r')
        elif in_string and char == '\t':
            result.append('\\t')
        else:
            result.append(char)
    return ''.join(result)


def _parse_response(raw: str) -> list:
    """解析 Claude 返回的 JSON，含多重容错"""
    raw = raw.strip()
    # 截断修复
    if not raw.endswith("]"):
        last = raw.rfind("}")
        if last != -1:
            raw = raw[:last + 1] + "]"
    # 先直接解析
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass
    # 修复未转义换行符后再解析
    try:
        return json.loads(_fix_json_string(raw))
    except json.JSONDecodeError:
        pass
    # 最后兜底：用 regex 逐个提取对象
    import re
    objects = []
    depth = 0
    start = None
    for i, ch in enumerate(raw):
        if ch == '{':
            if depth == 0:
                start = i
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0 and start is not None:
                fragment = raw[start:i + 1]
                try:
                    objects.append(json.loads(_fix_json_string(fragment)))
                except json.JSONDecodeError:
                    pass
    return objects


async def generate_tests(page_analysis: PageAnalysis) -> List[TestCase]:
    client = AsyncOpenAI(
        api_key=settings.anthropic_api_key,
        base_url=settings.api_base_url,
    )

    async def _call() -> List[TestCase]:
        response = await client.chat.completions.create(
            model=settings.api_model,
            max_tokens=4096,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": _build_user_prompt(page_analysis)},
            ],
        )
        raw = response.choices[0].message.content or "[]"
        # 去掉可能的 markdown 代码块
        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[-1]
            raw = raw.rsplit("```", 1)[0]
        data = _parse_response(raw)
        test_cases = []
        for i, item in enumerate(data):
            steps = [
                TestStep(description=s.get("description", ""), code_line=s.get("code_line", ""))
                for s in item.get("steps", [])
            ]
            test_cases.append(TestCase(
                test_id=item.get("test_id", f"tc-{i+1:03d}"),
                name=item.get("name", f"测试 {i+1}"),
                category=item.get("category", "functional"),
                priority=item.get("priority", 2),
                description=item.get("description", ""),
                steps=steps,
                full_code=item.get("full_code", ""),
                estimated_duration_s=item.get("estimated_duration_s", 10),
            ))
        return test_cases

    return await _call()

