function SafeRoutePanel({ loading, error, result }) {
  const route = result?.route

  return (
    <section className="border border-slate-700/70 bg-hydro-card p-4">
      <h2 className="text-sm font-semibold text-white">Route status</h2>

      {loading ? (
        <p className="mt-3 text-sm text-slate-300">Calculating route…</p>
      ) : error ? (
        <p className="mt-3 text-sm text-rose-300">{error}</p>
      ) : route ? (
        <div className="mt-3 space-y-2 text-sm text-slate-300">
          <p>
            Distance: {route.distance_m.toLocaleString(undefined, {
              maximumFractionDigits: 1,
            })}{' '}
            m
          </p>
          <p>Road segments: {route.road_ids.length}</p>
          <p>Flood-risk assessment: unavailable</p>
          {result.warnings.map((warning) => (
            <p className="text-amber-200" key={warning}>
              {warning}
            </p>
          ))}
        </div>
      ) : (
        <p className="mt-3 text-sm leading-6 text-slate-300">
          Enter the start and destination OSM node IDs to request a route.
        </p>
      )}

      <p className="mt-4 border-t border-slate-700 pt-3 text-xs leading-5 text-amber-200">
        A shortest-distance route does not guarantee road safety. Verify local
        conditions and follow official instructions.
      </p>
    </section>
  )
}

export default SafeRoutePanel