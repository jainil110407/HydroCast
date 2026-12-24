import { ResponsiveContainer, Bar, BarChart, CartesianGrid, Legend, Tooltip, XAxis, YAxis } from 'recharts'
import { formatLocalTime, formatTime } from '../../utils/formatters'

function RainfallChart({ records, metric = 'precipitation_mm', height = 260 }) {
  const label = metric === 'precipitation_mm' ? 'Rainfall (mm)' : 'Intensity (mm/hour)'
  const data = records.map((record) => ({ ...record, label: formatTime(record.timestamp) }))
  return (
    <div className="h-[260px] w-full" style={{ height }}>
      <ResponsiveContainer>
        <BarChart data={data} margin={{ top: 12, right: 8, left: -18, bottom: 0 }}>
          <CartesianGrid stroke="#334155" strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="label" minTickGap={36} stroke="#94a3b8" tick={{ fontSize: 11 }} />
          <YAxis stroke="#94a3b8" tick={{ fontSize: 11 }} allowDecimals={false} />
          <Tooltip labelFormatter={(_, payload) => payload?.[0]?.payload?.timestamp ? formatLocalTime(payload[0].payload.timestamp) : ''} formatter={(value) => [value ?? 'Unavailable', label]} contentStyle={{ background: '#0D1F35', border: '1px solid #334155' }} />
          <Legend />
          <Bar dataKey={(item) => item.data_type === 'HISTORICAL' ? item[metric] : null} name="Historical / reanalysis" fill="#3B82F6" />
          <Bar dataKey={(item) => item.data_type === 'FORECAST' ? item[metric] : null} name="Forecast" fill="#22D3EE" />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

export default RainfallChart
