import { useEffect, useState } from 'react'

export type Route =
  | { name: 'today' }
  | { name: 'measure'; customerId?: number; reuse?: boolean; garment?: string }
  | { name: 'customers'; id?: number }
  | { name: 'order'; id: number }

export function parseHash(hash: string): Route {
  const [path, query = ''] = hash.replace(/^#\/?/, '').split('?')
  const parts = path.split('/').filter(Boolean)
  const params = new URLSearchParams(query)
  switch (parts[0]) {
    case 'measure':
      return {
        name: 'measure',
        customerId: params.get('customer') ? Number(params.get('customer')) : undefined,
        reuse: params.get('reuse') === '1',
        garment: params.get('garment') ?? undefined,
      }
    case 'customers':
      return { name: 'customers', id: parts[1] ? Number(parts[1]) : undefined }
    case 'order':
      return parts[1] ? { name: 'order', id: Number(parts[1]) } : { name: 'today' }
    default:
      return { name: 'today' }
  }
}

export function go(path: string) {
  window.location.hash = path.startsWith('#') ? path : `#${path}`
}

export function useRoute(): Route {
  const [route, setRoute] = useState<Route>(() => parseHash(window.location.hash))
  useEffect(() => {
    const onChange = () => {
      setRoute(parseHash(window.location.hash))
      window.scrollTo({ top: 0 })
    }
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])
  return route
}
