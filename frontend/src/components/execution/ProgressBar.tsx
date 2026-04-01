interface Props {
  pct: number
  status: string
  message: string
}

export default function ProgressBar({ pct, status, message }: Props) {
  const colorMap: Record<string, string> = {
    crawling: 'bg-blue-500',
    generating: 'bg-purple-500',
    executing: 'bg-indigo-500',
    completed: 'bg-green-500',
    failed: 'bg-red-500',
  }
  const barColor = colorMap[status] ?? 'bg-indigo-500'

  return (
    <div>
      <div className="flex justify-between items-center mb-2">
        <span className="text-sm font-medium text-gray-300">{message}</span>
        <span className="text-sm text-gray-400">{pct}%</span>
      </div>
      <div className="w-full bg-gray-700 rounded-full h-2">
        <div
          className={`${barColor} h-2 rounded-full transition-all duration-500`}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  )
}
