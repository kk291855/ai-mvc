import { useState } from 'react'
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter'
import { vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism'
import type { TestCase } from '../../types'

interface Props {
  testCase: TestCase
}

const categoryColor: Record<string, string> = {
  smoke: 'bg-blue-900 text-blue-300',
  functional: 'bg-purple-900 text-purple-300',
  edge_case: 'bg-orange-900 text-orange-300',
}

const categoryLabel: Record<string, string> = {
  smoke: '冒烟测试',
  functional: '功能测试',
  edge_case: '边界测试',
}

export default function TestCaseCard({ testCase: tc }: Props) {
  const [expanded, setExpanded] = useState(false)

  return (
    <div className="bg-gray-800 border border-gray-700 rounded-xl p-4">
      <div className="flex items-start justify-between gap-3">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap mb-1">
            <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${categoryColor[tc.category] ?? 'bg-gray-700 text-gray-300'}`}>
              {categoryLabel[tc.category] ?? tc.category}
            </span>
            <span className="text-xs text-gray-500">优先级 P{tc.priority}</span>
            <span className="text-xs text-gray-500">~{tc.estimated_duration_s}s</span>
          </div>
          <div className="font-medium text-gray-100 truncate">{tc.name}</div>
          <div className="text-sm text-gray-400 mt-0.5">{tc.description}</div>
        </div>
        <button
          onClick={() => setExpanded(!expanded)}
          className="text-indigo-400 hover:text-indigo-300 text-sm shrink-0"
        >
          {expanded ? '收起' : '展开'}
        </button>
      </div>

      {expanded && (
        <div className="mt-4 space-y-3">
          {/* Steps */}
          {tc.steps.length > 0 && (
            <div>
              <div className="text-xs text-gray-500 font-medium mb-2 uppercase tracking-wide">执行步骤</div>
              <ol className="space-y-1">
                {tc.steps.map((step, i) => (
                  <li key={i} className="flex gap-2 text-sm">
                    <span className="text-indigo-400 font-mono shrink-0">{i + 1}.</span>
                    <div>
                      <span className="text-gray-300">{step.description}</span>
                      {step.code_line && (
                        <code className="block mt-0.5 text-xs text-green-400 font-mono bg-gray-900 px-2 py-0.5 rounded">
                          {step.code_line}
                        </code>
                      )}
                    </div>
                  </li>
                ))}
              </ol>
            </div>
          )}

          {/* Code */}
          <div>
            <div className="text-xs text-gray-500 font-medium mb-2 uppercase tracking-wide">完整代码</div>
            <div className="rounded-lg overflow-hidden text-xs">
              <SyntaxHighlighter
                language="python"
                style={vscDarkPlus}
                customStyle={{ margin: 0, fontSize: '0.75rem', maxHeight: '300px' }}
              >
                {tc.full_code}
              </SyntaxHighlighter>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
