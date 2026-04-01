import { useEffect, useRef } from 'react'

interface LogLine {
  level: string
  text: string
  timestamp?: number
}

interface Props {
  logs: LogLine[]
}

export default function LogStream({ logs }: Props) {
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [logs])

  const colorMap: Record<string, string> = {
    info: 'text-gray-300',
    warn: 'text-yellow-400',
    error: 'text-red-400',
  }

  return (
    <div className="bg-gray-900 rounded-lg p-3 h-64 overflow-y-auto font-mono text-xs space-y-0.5">
      {logs.length === 0 ? (
        <span className="text-gray-600">等待日志...</span>
      ) : (
        logs.map((line, i) => (
          <div key={i} className={colorMap[line.level] ?? 'text-gray-300'}>
            <span className="text-gray-600 mr-2">{'>'}</span>
            {line.text}
          </div>
        ))
      )}
      <div ref={bottomRef} />
    </div>
  )
}
