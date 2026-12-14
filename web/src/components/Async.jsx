// One consistent loading and error state (with Retry) for everything that reads server data.
export const Skeleton = ({ rows = 3, height = 88 }) => (
  <div role="status" aria-busy="true" aria-label="Loading" className="skel-wrap">
    {Array.from({ length: rows }, (_, i) => <div key={i} className="skel" style={{ height }} />)}
    <span className="sr">Loading…</span>
  </div>)
export function ErrorState({ error, onRetry }) {
  return (
    <div className="card errbox" role="alert">
      <strong>{error.status === 0 ? 'The server is not reachable' : error.status === 403 ? 'You do not have access to this' : 'Something went wrong'}</strong>
      <p className="sub">{error.message}</p>
      {error.status !== 403 && <button type="button" className="btn primary" onClick={onRetry}>Try again</button>}
    </div>)
}
export function Async({ queries, skeleton = <Skeleton />, children }) {
  const list = Array.isArray(queries) ? queries : [queries]
  const bad = list.find((q) => q.isError)
  if (bad) return <ErrorState error={bad.error} onRetry={() => list.filter((q) => q.isError).forEach((q) => q.refetch())} />
  if (list.some((q) => q.isLoading)) return skeleton
  return children(...list.map((q) => q.data))
}
