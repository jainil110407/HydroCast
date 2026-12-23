const API_BASE_URL = import.meta.env.VITE_API_BASE_URL?.trim()

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

export async function requestApi(path, options = {}) {
  if (!API_BASE_URL) {
    throw new ApiError('Live API is not configured. A confirmed backend contract is required.')
  }

  const controller = new AbortController()
  const timeoutId = window.setTimeout(() => controller.abort(), options.timeoutMs ?? 10000)

  try {
    const response = await fetch(new URL(path, API_BASE_URL), {
      ...options,
      signal: controller.signal,
    })
    if (!response.ok) {
      throw new ApiError(`Request failed (${response.status}).`, response.status)
    }
    return response.json()
  } catch (error) {
    if (error.name === 'AbortError') {
      throw new ApiError('The request timed out. Please try again.')
    }
    throw error
  } finally {
    window.clearTimeout(timeoutId)
  }
}

// TODO: Add endpoint-specific functions only after Members 3 and 4 confirm
// their routes, request payloads, response schemas, and error contracts.
