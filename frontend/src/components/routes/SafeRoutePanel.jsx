function SafeRoutePanel({
  loading,
  error,
  result,
  originAddress,
  destinationAddress,
}) {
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
          {originAddress && (
            <p>
              <span className="text-slate-400">Nearest start road:</span>{' '}
              {originAddress}
            </p>
          )}

          {destinationAddress && (
            <p>
              <span className="text-slate-400">Nearest destination road:</span>{' '}
              {destinationAddress}
            </p>
          )}

          <p>
            Start node ID: {result.start_node_id}
          </p>

          <p>
            Destination node ID: {result.destination_node_id}
          </p>

          <p>
            Distance:{' '}
            {route.distance_m.toLocaleString(undefined, {
              maximumFractionDigits: 1,
            })}{' '}
            m
          </p>

          <p>Road segments: {route.road_ids.length}</p>

          {result.warnings.map((warning) => (
            <p className="text-amber-200" key={warning}>
              {warning}
            </p>
          ))}
        </div>
      ) : (
        <p className="mt-3 text-sm leading-6 text-slate-300">
          Select an origin and destination within Vadodara.
        </p>
      )}

      <p className="mt-4 border-t border-slate-700 pt-3 text-xs leading-5 text-amber-200">
        This shortest-distance route is not a flood-safety recommendation.
        Verify local conditions and official instructions.
    </p>
  </section>
  )
}

export default SafeRoutePanel