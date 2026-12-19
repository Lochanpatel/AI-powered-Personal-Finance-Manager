export default function Loading({ label = 'Loading your financial data…' }: { label?: string }) {
  return <div className="loading-state" role="status"><span className="spinner" />{label}</div>
}
