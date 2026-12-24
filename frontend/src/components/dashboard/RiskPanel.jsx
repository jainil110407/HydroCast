function RiskPanel({ accumulation }) {
  const record = accumulation?.records?.at(-1)
  const available = record?.risk_category && record?.estimated_accumulation_m3 !== null
  return (
    <section className="border border-slate-700/70 bg-hydro-card p-4">
      <h2 className="text-sm font-semibold text-white">Accumulation screening status</h2>
      {available ? <p className="mt-3 text-sm text-slate-200">{record.risk_category}</p> : <p className="mt-3 text-sm leading-6 text-slate-300">Unavailable — hydrology inputs are incomplete. No flood-depth prediction is available.</p>}
      <p className="mt-3 text-xs text-slate-500">Current output status: {record?.status ?? 'data unavailable'}</p>
    </section>
  )
}

export default RiskPanel
