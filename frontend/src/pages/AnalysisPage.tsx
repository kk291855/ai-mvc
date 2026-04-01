import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { executeTests, getTask } from '../api/endpoints'
import ProgressBar from '../components/execution/ProgressBar'
import TestCaseCard from '../components/testcase/TestCaseCard'
import { useTestRun } from '../hooks/useTestRun'
import type { Task } from '../types'

export default function AnalysisPage() {
  const { taskId } = useParams<{ taskId: string }>()
  const navigate = useNavigate()
  const [task, setTask] = useState<Task | null>(null)
  const { status, progressPct, logs } = useTestRun(taskId ?? null)

  // Poll for task data
  useEffect(() => {
    if (!taskId) return
    const poll = async () => {
      try {
        const res = await getTask(taskId)
        setTask(res.data)
      } catch {
        // ignore
      }
    }
    poll()
    const interval = setInterval(poll, 2000)
    return () => clearInterval(interval)
  }, [taskId])

  const handleExecute = async () => {
    if (!taskId) return
    try {
      await executeTests(taskId)
      navigate(`/tasks/${taskId}/run`)
    } catch (e) {
      console.error(e)
    }
  }

  const currentStatus = status ?? task?.status ?? 'pending'

  const stageLabel: Record<string, string> = {
    pending: '等待中...',
    crawling: '正在爬取页面...',
    generating: 'AI 生成测试中...',
    executing: '执行测试中...',
    completed: '准备就绪',
    failed: '出错了',
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white mb-1">页面分析</h2>
        <p className="text-gray-400 text-sm truncate">{task?.url}</p>
      </div>

      {/* Progress */}
      <div className="bg-gray-800 border border-gray-700 rounded-xl p-5">
        <ProgressBar pct={progressPct} status={currentStatus} message={stageLabel[currentStatus] ?? ''} />

        {/* Stage indicators */}
        <div className="flex gap-4 mt-4">
          {['crawling', 'generating', 'completed'].map((stage, i) => {
            const stages = ['crawling', 'generating', 'executing', 'completed', 'failed']
            const currentIdx = stages.indexOf(currentStatus)
            const stageIdx = stages.indexOf(stage)
            const done = currentIdx > stageIdx || currentStatus === 'completed'
            const active = currentStatus === stage || (stage === 'generating' && currentStatus === 'executing')
            return (
              <div key={stage} className="flex items-center gap-2 text-sm">
                <div className={`w-2 h-2 rounded-full ${done ? 'bg-green-400' : active ? 'bg-indigo-400 animate-pulse' : 'bg-gray-600'}`} />
                <span className={done ? 'text-green-400' : active ? 'text-indigo-300' : 'text-gray-500'}>
                  {['页面爬取', 'AI 生成', '执行就绪'][i]}
                </span>
              </div>
            )
          })}
        </div>

        {/* Recent logs */}
        {logs.length > 0 && (
          <div className="mt-3 text-xs text-gray-400 font-mono space-y-0.5 max-h-24 overflow-y-auto">
            {logs.slice(-5).map((l, i) => (
              <div key={i} className={l.level === 'error' ? 'text-red-400' : 'text-gray-400'}>
                {l.text}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Page info */}
      {task?.page_analysis && (
        <div className="bg-gray-800 border border-gray-700 rounded-xl p-5">
          <h3 className="font-semibold text-gray-200 mb-3">页面结构</h3>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-center">
            {[
              { label: '表单', value: task.page_analysis.forms.length },
              { label: '按钮', value: task.page_analysis.buttons.length },
              { label: '链接', value: task.page_analysis.links.length },
              { label: '标题', value: task.page_analysis.headings.length },
            ].map((item) => (
              <div key={item.label} className="bg-gray-900 rounded-lg p-3">
                <div className="text-2xl font-bold text-indigo-400">{item.value}</div>
                <div className="text-gray-400 text-sm">{item.label}</div>
              </div>
            ))}
          </div>
          <div className="mt-3 text-sm text-gray-400">
            页面标题：<span className="text-gray-200">{task.page_analysis.title}</span>
            <span className="ml-4">爬取耗时：{task.page_analysis.crawl_duration_ms}ms</span>
          </div>
        </div>
      )}

      {/* Test cases */}
      {task?.test_cases && task.test_cases.length > 0 && (
        <div>
          <div className="flex items-center justify-between mb-3">
            <h3 className="font-semibold text-gray-200">
              生成的测试用例 ({task.test_cases.length})
            </h3>
            <button
              onClick={handleExecute}
              className="bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium px-5 py-2 rounded-lg transition-colors"
            >
              执行所有测试
            </button>
          </div>
          <div className="space-y-3">
            {task.test_cases.map((tc) => (
              <TestCaseCard key={tc.test_id} testCase={tc} />
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
