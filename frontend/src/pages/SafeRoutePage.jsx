import { useState } from 'react'
import FloodMap from '../components/map/FloodMap'
import SafeRoutePanel from '../components/routes/SafeRoutePanel'

function SafeRoutePage() {
  const [submitted, setSubmitted] = useState(false)
  return <div className="mx-auto max-w-[1400px] space-y-5"><div><h1 className="text-xl font-semibold text-white">Safe routes</h1><p className="mt-1 text-sm text-slate-400">Prepare route details while backend routing integration is pending.</p></div><div className="grid gap-5 lg:grid-cols-[340px_minmax(0,1fr)]"><div className="space-y-5"><form className="border border-slate-700/70 bg-hydro-card p-4" onSubmit={(event) => { event.preventDefault(); setSubmitted(true) }}><h2 className="text-sm font-semibold text-white">Route request</h2><label className="mt-4 block text-sm text-slate-300" htmlFor="origin">Origin<input id="origin" name="origin" required className="mt-1 w-full border border-slate-600 bg-hydro-background px-3 py-2 text-white outline-none focus:border-hydro-cyan" placeholder="Enter origin" /></label><label className="mt-4 block text-sm text-slate-300" htmlFor="destination">Destination<input id="destination" name="destination" required className="mt-1 w-full border border-slate-600 bg-hydro-background px-3 py-2 text-white outline-none focus:border-hydro-cyan" placeholder="Enter destination" /></label><button type="submit" className="mt-4 w-full bg-hydro-blue px-3 py-2 text-sm font-semibold text-white hover:bg-blue-500">Check route availability</button></form><SafeRoutePanel submitted={submitted} /></div><div><FloodMap compact /><p className="mt-2 text-xs text-slate-500">Reference map only. No route geometry, distance, ETA, or road-safety recommendation is generated.</p></div></div></div>
}

export default SafeRoutePage
