import type { ReactNode } from 'react'
import type { LucideIcon } from 'lucide-react'

type Props = { icon: LucideIcon; title: string; copy: string; action?: ReactNode }
export default function EmptyState({ icon: Icon, title, copy, action }: Props) {
  return <div className="empty-state"><span className="empty-icon"><Icon size={21} /></span><h3>{title}</h3><p>{copy}</p>{action}</div>
}
