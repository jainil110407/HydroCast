import { BrainCircuit } from 'lucide-react'

function PredictionPage() {
  return <div className="mx-auto max-w-3xl space-y-5"><div><h1 className="text-xl font-semibold text-white">Predictions</h1><p className="mt-1 text-sm text-slate-400">AI integration status and future prediction workspace.</p></div><section className="border border-slate-700/70 bg-hydro-card p-6"><BrainCircuit className="text-hydro-cyan" size={28} aria-hidden="true" /><h2 className="mt-4 text-lg font-semibold text-white">Prediction output unavailable</h2><p className="mt-2 max-w-2xl text-sm leading-6 text-slate-300">The AI model interface and prediction API have not been supplied. This page will show documented model outputs, their timestamp, input provenance, and uncertainty information when a confirmed integration contract is available.</p><ul className="mt-5 list-disc space-y-2 pl-5 text-sm text-slate-400"><li>No flood depth, water level, risk score, future inundation location, or AI alert is displayed without a validated source.</li><li>Current hydrology outputs cannot provide a validated flood-depth prediction.</li></ul></section></div>
}

export default PredictionPage
