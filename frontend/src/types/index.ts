export type TaskStatus = 'pending' | 'crawling' | 'generating' | 'executing' | 'completed' | 'failed'

export interface PageElement {
  element_type: string
  tag: string
  text?: string
  placeholder?: string
  name?: string
  id?: string
  href?: string
  selector: string
  aria_label?: string
  is_visible: boolean
  parent_form_id?: string
}

export interface FormInfo {
  form_id?: string
  action?: string
  method: string
  fields: PageElement[]
  submit_buttons: PageElement[]
}

export interface PageAnalysis {
  url: string
  title: string
  meta_description?: string
  forms: FormInfo[]
  buttons: PageElement[]
  links: PageElement[]
  headings: PageElement[]
  raw_element_count: number
  screenshot_base64?: string
  crawl_duration_ms: number
}

export interface TestStep {
  description: string
  code_line: string
}

export interface TestCase {
  test_id: string
  name: string
  category: string
  priority: number
  description: string
  steps: TestStep[]
  full_code: string
  estimated_duration_s: number
}

export interface TestResult {
  test_id: string
  test_name: string
  status: 'passed' | 'failed' | 'error' | 'timeout'
  duration_ms: number
  error_message?: string
  screenshot_path?: string
  log_lines: string[]
}

export interface Task {
  task_id: string
  url: string
  status: TaskStatus
  created_at: string
  page_analysis?: PageAnalysis
  test_cases: TestCase[]
  test_results: TestResult[]
  error?: string
  total_duration_ms?: number
}

export type WSMessage =
  | { type: 'status'; status: TaskStatus; progress_pct: number; message: string }
  | { type: 'log'; level: 'info' | 'warn' | 'error'; text: string }
  | { type: 'test_start'; test_id: string; test_name: string; index: number; total: number }
  | { type: 'test_end'; test_id: string; status: 'passed' | 'failed'; duration_ms: number; error?: string }
  | { type: 'screenshot'; test_id: string; url: string }
  | { type: 'completed'; summary: { passed: number; failed: number; total: number } }
  | { type: 'error'; message: string }
  | { type: 'ping' }
