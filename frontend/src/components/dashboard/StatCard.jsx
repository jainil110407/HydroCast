function StatCard({ label, value, detail, tone = 'default' }) {
  const tones = { default: 'text-slate-100', cyan: 'text-hydro-cyan', warning: 'text-amber-300' }
  return (
    <section className="border border-slate-700/70 bg-hydro-card p-4">
      <p className="text-xs font-medium uppercase tracking-wide text-slate-400">{label}</p>
      <p className={`mt-2 text-xl font-semibold ${tones[tone]}`}>{value}</p>
      {detail && <p className="mt-1 text-xs leading-5 text-slate-400">{detail}</p>}
    </section>
  )
}

export default StatCard
