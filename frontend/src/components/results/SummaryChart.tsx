import { PieChart, Pie, Cell, Legend, Tooltip, ResponsiveContainer } from 'recharts'

interface Props {
  passed: number
  failed: number
  total: number
}

export default function SummaryChart({ passed, failed, total }: Props) {
  const data = [
    { name: '通过', value: passed, color: '#22c55e' },
    { name: '失败', value: failed, color: '#ef4444' },
  ].filter((d) => d.value > 0)

  if (data.length === 0) {
    return (
      <div className="text-center text-gray-500 py-8">暂无数据</div>
    )
  }

  return (
    <div className="flex items-center gap-8">
      <div style={{ width: 180, height: 180 }}>
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={data}
              cx="50%"
              cy="50%"
              innerRadius={50}
              outerRadius={80}
              paddingAngle={3}
              dataKey="value"
            >
              {data.map((entry, index) => (
                <Cell key={index} fill={entry.color} />
              ))}
            </Pie>
            <Tooltip
              contentStyle={{ backgroundColor: '#1f2937', border: '1px solid #374151', borderRadius: '8px' }}
              labelStyle={{ color: '#f9fafb' }}
            />
          </PieChart>
        </ResponsiveContainer>
      </div>
      <div className="space-y-3">
        <div className="text-3xl font-bold text-white">{total} <span className="text-gray-400 text-base font-normal">个测试</span></div>
        <div className="flex items-center gap-2">
          <div className="w-3 h-3 rounded-full bg-green-500" />
          <span className="text-gray-300">{passed} 通过</span>
          <span className="text-gray-500 text-sm">({total > 0 ? Math.round(passed / total * 100) : 0}%)</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-3 h-3 rounded-full bg-red-500" />
          <span className="text-gray-300">{failed} 失败</span>
          <span className="text-gray-500 text-sm">({total > 0 ? Math.round(failed / total * 100) : 0}%)</span>
        </div>
      </div>
    </div>
  )
}
