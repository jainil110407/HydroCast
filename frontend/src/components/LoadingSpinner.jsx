import { LoaderCircle } from 'lucide-react'

function LoadingSpinner({ label = 'Loading' }) {
  return (
    <div className="flex items-center justify-center gap-2 text-sm text-slate-300" role="status">
      <LoaderCircle className="animate-spin text-hydro-cyan" aria-hidden="true" size={20} />
      <span>{label}</span>
    </div>
  )
}

export default LoadingSpinner
