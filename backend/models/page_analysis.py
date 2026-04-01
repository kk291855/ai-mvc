from enum import Enum
from typing import List, Optional
from pydantic import BaseModel


class ElementType(str, Enum):
    BUTTON = "button"
    INPUT = "input"
    FORM = "form"
    LINK = "link"
    SELECT = "select"
    TEXTAREA = "textarea"
    HEADING = "heading"


class PageElement(BaseModel):
    element_type: ElementType
    tag: str
    text: Optional[str] = None
    placeholder: Optional[str] = None
    name: Optional[str] = None
    id: Optional[str] = None
    href: Optional[str] = None
    selector: str
    aria_label: Optional[str] = None
    is_visible: bool = True
    parent_form_id: Optional[str] = None


class FormInfo(BaseModel):
    form_id: Optional[str] = None
    action: Optional[str] = None
    method: str = "get"
    fields: List[PageElement] = []
    submit_buttons: List[PageElement] = []


class PageAnalysis(BaseModel):
    url: str
    title: str
    meta_description: Optional[str] = None
    forms: List[FormInfo] = []
    buttons: List[PageElement] = []
    links: List[PageElement] = []
    headings: List[PageElement] = []
    raw_element_count: int = 0
    screenshot_base64: Optional[str] = None
    crawl_duration_ms: int = 0
