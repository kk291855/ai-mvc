import { useState } from 'react'
import type { TestResult } from '../../types'

interface Props {
  result: TestResult
  screenshotUrl?: string
}

const statusConfig = {
  passed: { label: '通过', cls: 'bg-green-900 text-green-300', icon: '✓' },
  failed: { label: '失败', cls: 'bg-red-900 text-red-300', icon: '✗' },
  error: { label: '错误', cls: 'bg-orange-900 text-orange-300', icon: '!' },
  timeout: { label: '超时', cls: 'bg-yellow-900 text-yellow-300', icon: '⏱' },
}

export default function TestResultRow({ result, screenshotUrl }: Props) {
  const [showError, setShowError] = useState(false)
  const [showScreenshot, setShowScreenshot] = useState(false)
  const cfg = statusConfig[result.status] ?? statusConfig.error

  const durationLabel =
    result.duration_ms < 1000
      ? `${result.duration_ms}ms`
      : `${(result.duration_ms / 1000).toFixed(1)}s`

  return (
    <div className="bg-gray-900 rounded-lg p-3">
      <div className="flex items-center gap-3">
        <span className={`text-xs px-2 py-0.5 rounded-full font-medium shrink-0 ${cfg.cls}`}>
          {cfg.icon} {cfg.label}
        </span>
        <span className="text-gray-200 text-sm flex-1 truncate">
          {result.test_name || result.test_id}
        </span>
        <span className="text-gray-500 text-xs shrink-0">{durationLabel}</span>
        {result.error_message && (
          <button
            onClick={() => setShowError(!showError)}
            className="text-xs text-red-400 hover:text-red-300 shrink-0"
          >
            {showError ? '收起' : '详情'}
          </button>
        )}
        {screenshotUrl && (
          <button
            onClick={() => setShowScreenshot(!showScreenshot)}
            className="text-xs text-indigo-400 hover:text-indigo-300 shrink-0"
          >
            截图
          </button>
        )}
      </div>

      {showError && result.error_message && (
        <div className="mt-2 text-xs text-red-300 bg-red-950 rounded p-2 font-mono break-all">
          {result.error_message}
        </div>
      )}

      {showScreenshot && screenshotUrl && (
        <div className="mt-2">
          <img
            src={screenshotUrl}
            alt="Screenshot"
            className="max-h-48 rounded border border-gray-700 cursor-pointer hover:max-h-none transition-all"
            onClick={() => window.open(screenshotUrl, '_blank')}
          />
        </div>
      )}
    </div>
  )
}
