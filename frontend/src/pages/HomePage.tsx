import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { createTask } from '../api/endpoints'

export default function HomePage() {
  const [url, setUrl] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const navigate = useNavigate()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')

    let normalized = url.trim()
    if (!normalized) return
    if (!/^https?:\/\//i.test(normalized)) {
      normalized = 'https://' + normalized
    }

    try {
      new URL(normalized)
    } catch {
      setError('请输入有效的 URL')
      return
    }

    setLoading(true)
    try {
      const res = await createTask(normalized)
      navigate(`/tasks/${res.data.task_id}/analysis`)
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : '创建任务失败，请重试'
      setError(msg)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="flex flex-col items-center justify-center min-h-[70vh] text-center">
      <div className="mb-8">
        <h1 className="text-5xl font-bold text-white mb-3">
          Test<span className="text-indigo-400">Sprite</span>
        </h1>
        <p className="text-gray-400 text-lg">输入任意网址，AI 自动生成并执行测试用例</p>
      </div>

      <form onSubmit={handleSubmit} className="w-full max-w-xl">
        <div className="flex gap-2">
          <input
            type="text"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="https://example.com"
            className="flex-1 bg-gray-800 border border-gray-700 rounded-lg px-4 py-3 text-gray-100 placeholder-gray-500 focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
            disabled={loading}
          />
          <button
            type="submit"
            disabled={loading || !url.trim()}
            className="bg-indigo-600 hover:bg-indigo-500 disabled:bg-indigo-900 disabled:cursor-not-allowed text-white font-medium px-6 py-3 rounded-lg transition-colors"
          >
            {loading ? '分析中...' : '开始分析'}
          </button>
        </div>
        {error && <p className="mt-2 text-red-400 text-sm text-left">{error}</p>}
      </form>

      <div className="mt-12 grid grid-cols-3 gap-6 text-sm text-gray-500 max-w-xl">
        <div className="text-center">
          <div className="text-2xl mb-1">🔍</div>
          <div className="font-medium text-gray-300">页面分析</div>
          <div>自动提取表单和交互元素</div>
        </div>
        <div className="text-center">
          <div className="text-2xl mb-1">🤖</div>
          <div className="font-medium text-gray-300">AI 生成</div>
          <div>Claude 生成 Playwright 测试</div>
        </div>
        <div className="text-center">
          <div className="text-2xl mb-1">📊</div>
          <div className="font-medium text-gray-300">结果可视化</div>
          <div>实时进度 + 截图对比</div>
        </div>
      </div>
    </div>
  )
}
