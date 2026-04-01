import json
import re
from typing import List

from openai import AsyncOpenAI

from config import settings
from models.page_analysis import PageAnalysis
from models.test_case import TestCase, TestStep

SYSTEM_PROMPT = """你是一位专业的 QA 自动化工程师，擅长使用 Python Playwright 编写测试用例。
你的任务是根据网页 DOM 结构的分析结果，生成完整、可执行的 Playwright 测试用例。

## 输出要求
- 只输出一个合法的 JSON 数组，不要 markdown、不要代码块、不要任何解释文字。
- 每个测试用例的结构如下：
  {
    "test_id": "tc-<3位数字>",
    "name": "<中文测试名称>",
    "category": "<smoke|functional|edge_case>",
    "priority": <1|2|3>,
    "description": "<中文描述：本用例验证什么>",
    "steps": [{"description": "<中文步骤说明>", "code_line": "<单行 Python 语句>"}],
    "full_code": "<完整的异步 Python 函数，单个字符串>",
    "estimated_duration_s": <预计秒数（整数）>
  }

## 代码要求
- 使用 Python async/await 语法，基于 playwright.async_api
- 函数签名必须为：async def test_<英文下划线命名>(page):
- 首行必须是：await page.goto(url, wait_until='domcontentloaded')
- 导航后必须等待页面稳定：await page.wait_for_timeout(1500)
- **必须使用链式调用，禁止把 locator 赋值给变量后再调用**
  - ✓ 正确：await page.locator('#kw').fill('text', force=True)
  - ✗ 错误：el = page.locator('#kw'); await el('text')
- **所有 click/fill 都必须加 force=True 参数**
  - ✓ await page.locator('#kw').fill('百度一下', force=True)
  - ✓ await page.locator('#su').click(force=True)
- 不要使用 wait_for_load_state，用 wait_for_timeout 替代
- 断言使用 expect(page.locator(selector)).to_be_visible()
- 选择器优先级：data-testid > aria-label > name 属性 > id > CSS 选择器
- 函数内部不要 import（外部已处理）
- 每个函数独立、互不依赖
- **代码注释必须使用中文**

## 测试分类
1. smoke（优先级 1）：1-2 个用例，验证页面能加载、关键元素可见
2. functional（优先级 2）：对每个表单提交流程进行测试
3. edge_case（优先级 3）：空表单提交、边界条件测试

共生成 3-6 个测试用例，只输出 JSON 数组。"""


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

    return f"""请分析以下网页并生成 Playwright 测试用例：

## 目标 URL
{analysis.url}

## 页面标题
{analysis.title}

## 页面描述
{analysis.meta_description or "暂无"}

## 发现的表单（共 {len(analysis.forms)} 个）
{json.dumps(forms_data, ensure_ascii=False, indent=2)}

## 独立按钮（共 {len(analysis.buttons)} 个）
{json.dumps(buttons_data, ensure_ascii=False, indent=2)}

## 导航链接（共 {len(analysis.links)} 个）
{json.dumps(links_data, ensure_ascii=False, indent=2)}

## 生成要求
- page.goto() 使用 {analysis.url!r}
- 登录/注册表单：测试正常流程（用占位值填写）+ 空表单提交
- 搜索表单：使用关键词"测试"
- 使用上方提供的精确选择器
- 所有超时设为 10000ms
- 代码注释全部用中文

请输出 JSON 数组："""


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


# 已知不是 Locator 变量的标识符前缀（这些是合法的直接调用）
_SAFE_CALL_PREFIXES = ('page', 'context', 'browser', 'expect', 'assert')


def _fix_locator_callable(code: str) -> str:
    """修复 AI 将 Locator 当函数调用的错误。
    例如：await el('text')  →  await el.fill('text', force=True)
         await el()         →  await el.click(force=True)
    """
    lines = code.splitlines()
    fixed = []
    for line in lines:
        # 匹配 await <identifier>(<args>) 但排除已知安全前缀
        m = re.match(
            r'^(\s*)(await\s+)([a-zA-Z_]\w*)\s*\(([^)]*)\)(.*)',
            line
        )
        if m:
            indent, kw, name, args, tail = m.groups()
            # 如果 name 是 page/context 等直接调用，不动
            is_safe = any(name.startswith(p) for p in _SAFE_CALL_PREFIXES)
            # 如果 name 已经是 x.method 形式（Attribute 调用），不动
            # （这里 name 不含 '.'，所以只检查 is_safe）
            if not is_safe:
                args_stripped = args.strip()
                if args_stripped:
                    # 有参数 → 猜测是 fill
                    line = f"{indent}await {name}.fill({args_stripped}, force=True){tail}"
                else:
                    # 无参数 → 猜测是 click
                    line = f"{indent}await {name}.click(force=True){tail}"
        fixed.append(line)
    return '\n'.join(fixed)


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
            full_code = _fix_locator_callable(item.get("full_code", ""))
            test_cases.append(TestCase(
                test_id=item.get("test_id", f"tc-{i+1:03d}"),
                name=item.get("name", f"测试 {i+1}"),
                category=item.get("category", "functional"),
                priority=item.get("priority", 2),
                description=item.get("description", ""),
                steps=steps,
                full_code=full_code,
                estimated_duration_s=item.get("estimated_duration_s", 10),
            ))
        return test_cases

    return await _call()

