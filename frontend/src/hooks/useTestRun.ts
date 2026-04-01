import { useEffect, useRef, useState } from 'react'
import type { TaskStatus, TestResult, WSMessage } from '../types'
import { useWebSocket } from './useWebSocket'

interface LogLine {
  level: string
  text: string
  timestamp: number
}

interface Summary {
  passed: number
  failed: number
  total: number
}

export function useTestRun(taskId: string | null) {
  const { messages } = useWebSocket(taskId)
  const [status, setStatus] = useState<TaskStatus | null>(null)
  const [progressPct, setProgressPct] = useState(0)
  const [logs, setLogs] = useState<LogLine[]>([])
  const [testResults, setTestResults] = useState<Map<string, TestResult>>(new Map())
  const [summary, setSummary] = useState<Summary>({ passed: 0, failed: 0, total: 0 })
  const [screenshots, setScreenshots] = useState<Map<string, string>>(new Map())
  const processedCount = useRef(0)

  useEffect(() => {
    const newMessages = messages.slice(processedCount.current)
    processedCount.current = messages.length

    for (const msg of newMessages) {
      handleMessage(msg)
    }
  }, [messages])

  // Reset on taskId change
  useEffect(() => {
    processedCount.current = 0
    setStatus(null)
    setProgressPct(0)
    setLogs([])
    setTestResults(new Map())
    setSummary({ passed: 0, failed: 0, total: 0 })
    setScreenshots(new Map())
  }, [taskId])

  const handleMessage = (msg: WSMessage) => {
    switch (msg.type) {
      case 'status':
        setStatus(msg.status)
        setProgressPct(msg.progress_pct)
        break
      case 'log':
        setLogs((prev) => [...prev, { level: msg.level, text: msg.text, timestamp: Date.now() }])
        break
      case 'test_start':
        setSummary((prev) => ({ ...prev, total: msg.total }))
        break
      case 'test_end': {
        const result: TestResult = {
          test_id: msg.test_id,
          test_name: '',
          status: msg.status,
          duration_ms: msg.duration_ms,
          error_message: msg.error,
          log_lines: [],
        }
        setTestResults((prev) => {
          const next = new Map(prev)
          next.set(msg.test_id, result)
          return next
        })
        setSummary((prev) => ({
          ...prev,
          passed: prev.passed + (msg.status === 'passed' ? 1 : 0),
          failed: prev.failed + (msg.status !== 'passed' ? 1 : 0),
        }))
        break
      }
      case 'screenshot':
        setScreenshots((prev) => {
          const next = new Map(prev)
          next.set(msg.test_id, msg.url)
          return next
        })
        break
      case 'completed':
        setSummary(msg.summary)
        setProgressPct(100)
        break
    }
  }

  return { status, progressPct, logs, testResults, summary, screenshots }
}
