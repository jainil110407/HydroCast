import { useEffect, useState } from 'react'

export function useDataResource(path, validate) {
  const [state, setState] = useState({ data: null, error: null, loading: true })

  useEffect(() => {
    let active = true
    setState({ data: null, error: null, loading: true })

    fetch(path)
      .then((response) => {
        if (!response.ok) throw new Error(`Could not load ${path} (${response.status}).`)
        return response.json()
      })
      .then((data) => {
        if (validate && !validate(data)) throw new Error(`Invalid data format in ${path}.`)
        if (active) setState({ data, error: null, loading: false })
      })
      .catch((error) => {
        if (active) setState({ data: null, error: error.message, loading: false })
      })

    return () => { active = false }
  }, [path, validate])

  return state
}
