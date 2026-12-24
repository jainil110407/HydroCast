import { useEffect, useState } from 'react'

export function useDataResource(resource, validate) {
  const [state, setState] = useState({
    data: null,
    error: null,
    loading: true,
  })

  useEffect(() => {
    let active = true
    setState({ data: null, error: null, loading: true })

    const loadResource = () => {
      if (typeof resource === 'function') {
        return resource()
      }

      return fetch(resource).then((response) => {
        if (!response.ok) {
          throw new Error(`Could not load ${resource} (${response.status}).`)
        }
        return response.json()
      })
    }

    loadResource()
      .then((data) => {
        if (validate && !validate(data)) {
          throw new Error('The data source returned invalid data.')
        }
        if (active) setState({ data, error: null, loading: false })
      })
      .catch((error) => {
        if (active) {
          setState({ data: null, error: error.message, loading: false })
        }
      })

    return () => {
      active = false
    }
  }, [resource, validate])

  return state
}