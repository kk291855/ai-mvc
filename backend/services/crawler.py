import asyncio
import base64
import time
from typing import Any, Dict

from models.page_analysis import PageAnalysis, PageElement, FormInfo, ElementType


_EXTRACT_JS = """
() => {
  const getSelector = (el) => {
    if (el.id) return '#' + CSS.escape(el.id);
    const testid = el.getAttribute('data-testid');
    if (testid) return '[data-testid="' + testid + '"]';
    if (el.name) return el.tagName.toLowerCase() + '[name="' + el.name + '"]';
    const aria = el.getAttribute('aria-label');
    if (aria) return '[aria-label="' + aria + '"]';
    let path = el.tagName.toLowerCase();
    if (el.className) {
      const cls = el.className.toString().trim().split(/\\s+/)[0];
      if (cls) path += '.' + cls;
    }
    return path;
  };
  const isVisible = (el) => el.offsetParent !== null && el.offsetWidth > 0 && el.offsetHeight > 0;

  const forms = Array.from(document.querySelectorAll('form')).map(form => ({
    form_id: form.id || null,
    action: form.action || null,
    method: (form.method || 'get').toLowerCase(),
    fields: Array.from(form.querySelectorAll('input,select,textarea'))
      .filter(el => el.type !== 'hidden')
      .map(el => ({
        tag: el.tagName.toLowerCase(),
        element_type: el.tagName.toLowerCase() === 'select' ? 'select' :
                      el.tagName.toLowerCase() === 'textarea' ? 'textarea' : 'input',
        name: el.name || null, id: el.id || null,
        placeholder: el.placeholder || null,
        aria_label: el.getAttribute('aria-label') || null,
        selector: getSelector(el), is_visible: isVisible(el),
        text: null, href: null, parent_form_id: form.id || null,
      })),
    submit_buttons: Array.from(
      form.querySelectorAll('button[type=submit],button:not([type]),input[type=submit]')
    ).map(el => ({
      tag: el.tagName.toLowerCase(), element_type: 'button',
      text: (el.innerText || el.value || '').trim(),
      selector: getSelector(el), name: el.name || null, id: el.id || null,
      placeholder: null, aria_label: el.getAttribute('aria-label') || null,
      is_visible: isVisible(el), href: null, parent_form_id: form.id || null,
    })),
  }));

  const buttons = Array.from(
    document.querySelectorAll('button:not(form button),[role=button]:not(form [role=button])')
  ).filter(isVisible).slice(0, 20).map(el => ({
    tag: el.tagName.toLowerCase(), element_type: 'button',
    text: el.innerText.trim().slice(0, 80), selector: getSelector(el),
    name: el.name || null, id: el.id || null, placeholder: null,
    aria_label: el.getAttribute('aria-label') || null, is_visible: true,
    href: null, parent_form_id: null,
  }));

  const links = Array.from(
    document.querySelectorAll('nav a,header a,[role=navigation] a,a[href]')
  ).filter(el => {
    const href = el.href || '';
    return el.innerText.trim() && href && !href.startsWith('mailto:') && !href.startsWith('javascript:');
  }).slice(0, 10).map(el => ({
    tag: 'a', element_type: 'link',
    text: el.innerText.trim().slice(0, 80), href: el.href,
    selector: getSelector(el), name: null, id: el.id || null,
    placeholder: null, aria_label: el.getAttribute('aria-label') || null,
    is_visible: isVisible(el), parent_form_id: null,
  }));

  const headings = Array.from(document.querySelectorAll('h1,h2,h3')).slice(0, 10).map(el => ({
    tag: el.tagName.toLowerCase(), element_type: 'heading',
    text: el.innerText.trim().slice(0, 100), selector: getSelector(el),
    name: null, id: el.id || null, placeholder: null, aria_label: null,
    is_visible: isVisible(el), href: null, parent_form_id: null,
  }));

  return {
    title: document.title,
    meta_description: (document.querySelector('meta[name=description]') || {}).content || null,
    forms, buttons, links, headings,
    raw_element_count: document.querySelectorAll('*').length,
  };
}
"""


def _sync_crawl(url: str) -> PageAnalysis:
    from playwright.sync_api import sync_playwright

    start = time.time()
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"],
        )
        context = browser.new_context(
            viewport={"width": 1280, "height": 720},
            ignore_https_errors=True,
        )
        page = context.new_page()
        page.set_default_timeout(30000)

        try:
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            try:
                page.wait_for_load_state("networkidle", timeout=10000)
            except Exception:
                pass
        except Exception:
            pass

        data: Dict[str, Any] = page.evaluate(_EXTRACT_JS)
        screenshot_bytes = page.screenshot(full_page=True)
        browser.close()

    crawl_ms = int((time.time() - start) * 1000)
    screenshot_b64 = base64.b64encode(screenshot_bytes).decode()

    def parse_elements(items, default_type: ElementType) -> list:
        result = []
        for item in items:
            try:
                et = ElementType(item.get("element_type", default_type.value))
            except ValueError:
                et = default_type
            result.append(PageElement(
                element_type=et,
                tag=item.get("tag", "div"),
                text=item.get("text"),
                placeholder=item.get("placeholder"),
                name=item.get("name"),
                id=item.get("id"),
                href=item.get("href"),
                selector=item.get("selector", "unknown"),
                aria_label=item.get("aria_label"),
                is_visible=item.get("is_visible", True),
                parent_form_id=item.get("parent_form_id"),
            ))
        return result

    forms = []
    for f in data.get("forms", []):
        forms.append(FormInfo(
            form_id=f.get("form_id"),
            action=f.get("action"),
            method=f.get("method", "get"),
            fields=parse_elements(f.get("fields", []), ElementType.INPUT),
            submit_buttons=parse_elements(f.get("submit_buttons", []), ElementType.BUTTON),
        ))

    return PageAnalysis(
        url=url,
        title=data.get("title", ""),
        meta_description=data.get("meta_description"),
        forms=forms,
        buttons=parse_elements(data.get("buttons", []), ElementType.BUTTON),
        links=parse_elements(data.get("links", []), ElementType.LINK),
        headings=parse_elements(data.get("headings", []), ElementType.HEADING),
        raw_element_count=data.get("raw_element_count", 0),
        screenshot_base64=screenshot_b64,
        crawl_duration_ms=crawl_ms,
    )


async def crawl_page(url: str) -> PageAnalysis:
    return await asyncio.to_thread(_sync_crawl, url)
