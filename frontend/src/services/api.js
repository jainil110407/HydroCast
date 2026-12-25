const API_BASE_URL = import.meta.env.VITE_API_BASE_URL?.trim() || ''
const DEFAULT_TIMEOUT_MS = 60000

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

export async function requestApi(path, options = {}) {
  const { timeoutMs = DEFAULT_TIMEOUT_MS, ...fetchOptions } = options
  const controller = new AbortController()
  const timeoutId = window.setTimeout(
    () => controller.abort(),
    timeoutMs,
  )

  try {
    const url = API_BASE_URL
      ? new URL(path, `${API_BASE_URL.replace(/\/$/, '')}/`)
      : path
    const response = await fetch(url, {
      ...fetchOptions,
      signal: controller.signal,
    })

    if (!response.ok) {
      throw new ApiError(`Request failed (${response.status}).`, response.status)
    }

    return await response.json()
  } catch (error) {
    if (error instanceof Error && error.name === 'AbortError') {
      throw new ApiError('The request timed out. Please try again.')
    }
    throw error
  } finally {
    window.clearTimeout(timeoutId)
  }
}

export function getRainfall() {
  return requestApi('/api/rainfall')
}

export function getHydrology() {
  return requestApi('/api/hydrology')
}

export function getGisLayers() {
  return requestApi('/api/gis')
}

export function getFloodRisk() {
  return requestApi('/api/flood-risk')
}

export function postSafeRoute(request) {
  return requestApi('/api/safe-route', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(request),
  })
}
export function postSafeRouteByCoordinates(request) {
  return requestApi('/api/safe-route/by-coordinates', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(request),
  })
}
