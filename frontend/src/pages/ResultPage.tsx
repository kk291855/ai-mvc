import { useEffect, useRef } from 'react'
import { useParams } from 'react-router-dom'
import LogStream from '../components/execution/LogStream'
import ProgressBar from '../components/execution/ProgressBar'
import SummaryChart from '../components/results/SummaryChart'
import TestResultRow from '../components/results/TestResultRow'
import { useTestRun } from '../hooks/useTestRun'

export default function ResultPage() {
  const { taskId } = useParams<{ taskId: string }>()
  const { status, progressPct, logs, testResults, summary, screenshots } = useTestRun(taskId ?? null)
  const resultsArray = Array.from(testResults.values())

  const stageLabel: Record<string, string> = {
    pending: '等待开始...',
    executing: '测试执行中...',
    completed: `完成 · 通过 ${summary.passed}/${summary.total}`,
    failed: '执行出错',
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white mb-1">测试结果</h2>
        <p className="text-gray-400 text-sm">Task ID: {taskId}</p>
      </div>

      {/* Progress */}
      <div className="bg-gray-800 border border-gray-700 rounded-xl p-5">
        <ProgressBar
          pct={progressPct}
          status={status ?? 'pending'}
          message={stageLabel[status ?? 'pending'] ?? ''}
        />
      </div>

      {/* Summary chart */}
      {(summary.passed + summary.failed > 0 || status === 'completed') && (
        <div className="bg-gray-800 border border-gray-700 rounded-xl p-5">
          <h3 className="font-semibold text-gray-200 mb-4">执行概览</h3>
          <SummaryChart passed={summary.passed} failed={summary.failed} total={summary.total} />
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Log stream */}
        <div className="bg-gray-800 border border-gray-700 rounded-xl p-5">
          <h3 className="font-semibold text-gray-200 mb-3">实时日志</h3>
          <LogStream logs={logs} />
        </div>

        {/* Results list */}
        {resultsArray.length > 0 && (
          <div className="bg-gray-800 border border-gray-700 rounded-xl p-5">
            <h3 className="font-semibold text-gray-200 mb-3">用例结果</h3>
            <div className="space-y-2">
              {resultsArray.map((result) => (
                <TestResultRow
                  key={result.test_id}
                  result={result}
                  screenshotUrl={screenshots.get(result.test_id)}
                />
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
