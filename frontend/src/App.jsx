import { Navigate, Route, Routes } from 'react-router-dom'
import Navbar from './components/layout/Navbar'
import Sidebar from './components/layout/Sidebar'
import Dashboard from './pages/Dashboard'
import FloodMapPage from './pages/FloodMapPage'
import RainfallPage from './pages/RainfallPage'
import PredictionPage from './pages/PredictionPage'
import SafeRoutePage from './pages/SafeRoutePage'

function App() {
  return (
    <div className="min-h-screen bg-hydro-background text-slate-100">
      <Navbar />
      <Sidebar />
      <main className="min-h-[calc(100vh-4rem)] px-4 py-5 md:ml-60 md:px-6 lg:px-8">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/flood-map" element={<FloodMapPage />} />
          <Route path="/rainfall" element={<RainfallPage />} />
          <Route path="/predictions" element={<PredictionPage />} />
          <Route path="/safe-routes" element={<SafeRoutePage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </div>
  )
}

export default App
