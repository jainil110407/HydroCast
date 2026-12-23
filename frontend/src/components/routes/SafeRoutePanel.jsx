function SafeRoutePanel({ submitted }) {
  return (
    <section className="border border-slate-700/70 bg-hydro-card p-4">
      <h2 className="text-sm font-semibold text-white">Route status</h2>
      <p className="mt-3 text-sm leading-6 text-slate-300">{submitted ? 'Route search cannot run: the safe-route backend API and its request/response contract have not been provided.' : 'Enter an origin and destination to prepare a future route request.'}</p>
      <p className="mt-4 border-t border-slate-700 pt-3 text-xs leading-5 text-amber-200">Flood-aware route estimates do not guarantee road safety. Verify local conditions and follow official instructions.</p>
    </section>
  )
}

export default SafeRoutePanel
