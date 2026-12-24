import { BrainCircuit } from 'lucide-react'
import LoadingSpinner from '../components/LoadingSpinner'
import { useDataResource } from '../hooks/useDataResource'
import { getFloodRisk } from '../services/api'
import { formatLocalTime } from '../utils/formatters'

const validFloodRiskResponse = (data) =>
  typeof data?.status === 'string' &&
  typeof data?.model_status === 'string' &&
  Array.isArray(data?.predictions) &&
  typeof data?.message === 'string'

const BADGE_CLASSES = {
  LOW: 'border-emerald-500/40 bg-emerald-500/15 text-emerald-300',
  MODERATE: 'border-amber-500/40 bg-amber-500/15 text-amber-200',
  HIGH: 'border-orange-500/40 bg-orange-500/15 text-orange-300',
  SEVERE: 'border-rose-500/40 bg-rose-500/15 text-rose-300',
}

function formatMethod(method) {
  if (!method) return 'Unavailable'
  return method.replaceAll('_', ' ')
}

function PredictionPage() {
  const { data, error, loading } = useDataResource(
    getFloodRisk,
    validFloodRiskResponse,
  )

  const predictions = data?.predictions ?? []
  const hasPredictions = predictions.length > 0
  const latestTimestamp = predictions[0]?.timestamp ?? null

  const counts = predictions.reduce(
    (acc, item) => {
      const cat = item.risk_category ?? 'UNKNOWN'
      acc[cat] = (acc[cat] ?? 0) + 1
      return acc
    },
    {},
  )

  return (
    <div className="mx-auto max-w-[1400px] space-y-5">
      <div>
        <h1 className="text-xl font-semibold text-white">Predictions</h1>
        <p className="mt-1 text-sm text-slate-400">
          Rule-based flood-risk screening across Alkapuri · Sayajigunj · Akota.
        </p>
      </div>

      <section className="border border-slate-700/70 bg-hydro-card p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="flex items-start gap-3">
            <BrainCircuit
              className="mt-0.5 shrink-0 text-hydro-cyan"
              size={28}
              aria-hidden="true"
            />
            <div>
              <h2 className="text-lg font-semibold text-white">
                {loading
                  ? 'Loading flood-risk predictions…'
                  : error
                    ? 'Prediction API unavailable'
                    : hasPredictions
                      ? 'Flood-risk screening output'
                      : 'Prediction output unavailable'}
              </h2>
              {!loading && !error && (
                <p className="mt-1 max-w-3xl text-sm leading-6 text-slate-300">
                  {data.message}
                </p>
              )}
            </div>
          </div>

          {!loading && !error && (
            <div className="border border-slate-700/70 bg-hydro-surface px-3 py-2 text-xs text-slate-300">
              <div>
                Model status: <span className="text-white">{data.model_status}</span>
              </div>
              <div>
                Method: <span className="text-white">{formatMethod(data.prediction_method)}</span>
              </div>
              <div>
                Output status: <span className="text-white">{data.status}</span>
              </div>
              {latestTimestamp && (
                <div>
                  Timestamp: <span className="text-white">{formatLocalTime(latestTimestamp)}</span>
                </div>
              )}
            </div>
          )}
        </div>

        {loading && (
          <div className="mt-5">
            <LoadingSpinner label="Checking AI integration status" />
          </div>
        )}

        {error && (
          <p className="mt-4 text-sm leading-6 text-rose-300">{error}</p>
        )}

        {!loading && !error && hasPredictions && (
          <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
            <div className="border border-slate-700/70 bg-hydro-surface p-3">
              <p className="text-xs text-slate-400">Total areas</p>
              <p className="mt-1 text-xl font-semibold text-white">{predictions.length}</p>
            </div>
            {['LOW', 'MODERATE', 'HIGH', 'SEVERE'].map((category) => (
              <div
                key={category}
                className="border border-slate-700/70 bg-hydro-surface p-3"
              >
                <p className="text-xs text-slate-400">{category}</p>
                <p className="mt-1 text-xl font-semibold text-white">
                  {counts[category] ?? 0}
                </p>
              </div>
            ))}
          </div>
        )}

        <ul className="mt-5 list-disc space-y-1 pl-5 text-xs text-slate-400">
          <li>
            No flood depth, water level, or verified live flood alert is generated
            from current inputs.
          </li>
          <li>
            Rule-based screening uses provisional thresholds and flags{' '}
            <span className="text-slate-300">potential susceptibility</span>, not
            confirmed flooding.
          </li>
        </ul>
      </section>

      {!loading && !error && hasPredictions && (
        <section className="border border-slate-700/70 bg-hydro-card p-4">
          <h3 className="mb-3 text-sm font-semibold text-white">
            Area-level screening results ({predictions.length})
          </h3>
          <div className="max-h-[480px] overflow-auto border border-slate-700/70">
            <table className="w-full border-collapse text-left text-xs">
              <thead className="sticky top-0 bg-hydro-surface text-slate-300">
                <tr>
                  <th className="border-b border-slate-700 px-3 py-2">Area ID</th>
                  <th className="border-b border-slate-700 px-3 py-2">Cell ID</th>
                  <th className="border-b border-slate-700 px-3 py-2">Risk</th>
                  <th className="border-b border-slate-700 px-3 py-2">Score</th>
                  <th className="border-b border-slate-700 px-3 py-2">Quality</th>
                  <th className="border-b border-slate-700 px-3 py-2">Contributing factors</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800 text-slate-200">
                {predictions.map((item, idx) => {
                  const category = item.risk_category ?? 'UNKNOWN'
                  const badgeClass =
                    BADGE_CLASSES[category] ??
                    'border-slate-600 bg-slate-700/40 text-slate-200'
                                  const factors = Array.isArray(item.contributing_factors)
                    ? item.contributing_factors
                        .map((entry) => {
                          if (typeof entry === 'string') return entry
                          if (!entry || typeof entry !== 'object') return String(entry)
                          const label = String(entry.factor ?? 'factor').replaceAll('_', ' ')
                          const value = entry.value === null || entry.value === undefined ? 'null' : String(entry.value)
                          const pts = entry.points ?? 0
                          const elev =
                            entry.elevation_m !== undefined && entry.elevation_m !== null
                              ? `, elev ${entry.elevation_m} m`
                              : ''
                          return `${label}: ${value} (+${pts}${elev})`
                        })
                        .join(' | ')
                    : 'None'

                  return (
                    <tr
                      key={`${item.area_id ?? 'area'}-${item.cell_id ?? idx}`}
                      className="hover:bg-slate-800/50"
                    >
                      <td className="whitespace-nowrap px-3 py-2 font-mono text-white">
                        {item.area_id ?? '—'}
                      </td>
                      <td className="whitespace-nowrap px-3 py-2 font-mono text-slate-400">
                        {item.cell_id ?? '—'}
                      </td>
                      <td className="whitespace-nowrap px-3 py-2">
                        <span
                          className={`inline-block rounded border px-2 py-0.5 font-medium ${badgeClass}`}
                        >
                          {category}
                        </span>
                      </td>
                      <td className="whitespace-nowrap px-3 py-2">
                        {item.risk_score ?? 'null'}
                      </td>
                      <td className="whitespace-nowrap px-3 py-2 text-slate-300">
                        {item.data_quality ?? '—'}
                      </td>
                      <td className="px-3 py-2 text-slate-300">{factors}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  )
}

export default PredictionPage