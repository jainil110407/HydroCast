import { BrainCircuit } from 'lucide-react'
import LoadingSpinner from '../components/LoadingSpinner'
import { useDataResource } from '../hooks/useDataResource'
import { getFloodRisk } from '../services/api'

const validFloodRiskResponse = (data) =>
  typeof data?.status === 'string' &&
  typeof data?.model_status === 'string' &&
  Array.isArray(data?.predictions) &&
  typeof data?.message === 'string'

function PredictionPage() {
  const { data, error, loading } = useDataResource(
    getFloodRisk,
    validFloodRiskResponse,
  )

  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <div>
        <h1 className="text-xl font-semibold text-white">Predictions</h1>
        <p className="mt-1 text-sm text-slate-400">
          AI integration status and future prediction workspace.
        </p>
      </div>

      <section className="border border-slate-700/70 bg-hydro-card p-6">
        <BrainCircuit
          className="text-hydro-cyan"
          size={28}
          aria-hidden="true"
        />
        <h2 className="mt-4 text-lg font-semibold text-white">
          Prediction output unavailable
        </h2>

        {loading ? (
          <div className="mt-4">
            <LoadingSpinner label="Checking AI integration status" />
          </div>
        ) : error ? (
          <p className="mt-2 text-sm leading-6 text-rose-300">{error}</p>
        ) : (
          <>
            <p className="mt-2 text-sm leading-6 text-slate-300">
              {data.message}
            </p>
            <p className="mt-3 text-sm text-slate-400">
              Model status: {data.model_status} · Prediction records:{' '}
              {data.predictions.length}
            </p>
          </>
        )}

        <ul className="mt-5 list-disc space-y-2 pl-5 text-sm text-slate-400">
          <li>
            No flood depth, water level, risk score, future inundation location,
            or AI alert is displayed without a validated source.
          </li>
          <li>
            Current hydrology outputs cannot provide a validated flood-depth
            prediction.
          </li>
        </ul>
      </section>
    </div>
  )
}

export default PredictionPage