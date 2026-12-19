import type { LucideIcon } from 'lucide-react'
import { ArrowDownRight, ArrowUpRight } from 'lucide-react'

type Props = { label: string; value: string; note: string; icon: LucideIcon; tone?: 'green' | 'blue' | 'amber' | 'violet'; positive?: boolean }
export default function MetricCard({ label, value, note, icon: Icon, tone = 'green', positive }: Props) {
  return <article className="metric-card"><div className="metric-top"><span>{label}</span><span className={`metric-icon metric-${tone}`}><Icon size={18} strokeWidth={1.8} /></span></div><strong>{value}</strong><div className="metric-foot">{positive === undefined ? <span className="metric-note">{note}</span> : <span className={`metric-change ${positive ? 'change-positive' : 'change-negative'}`}>{positive ? <ArrowUpRight size={14} /> : <ArrowDownRight size={14} />}{note}</span>}<span className="metric-period">this month</span></div></article>
}
