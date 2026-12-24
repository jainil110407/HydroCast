function AlertPanel({ alerts = [] }) {
  return (
    <section className="border border-slate-700/70 bg-hydro-card p-4">
      <h2 className="text-sm font-semibold text-white">Verified alerts</h2>
      {alerts.length === 0 ? <p className="mt-3 text-sm text-slate-300">No verified alerts available.</p> : alerts.map((alert) => <article key={alert.id}>{alert.title}</article>)}
      <p className="mt-3 text-xs text-slate-500">Alert integration awaits a confirmed backend contract.</p>
    </section>
  )
}

export default AlertPanel
