import type { ReactNode } from 'react'

type Props = { eyebrow?: string; title: string; description?: string; action?: ReactNode }
export default function PageHeader({ eyebrow, title, description, action }: Props) {
  return <div className="page-heading"><div>{eyebrow && <span className="eyebrow">{eyebrow}</span>}<h1>{title}</h1>{description && <p>{description}</p>}</div>{action && <div className="heading-action">{action}</div>}</div>
}
