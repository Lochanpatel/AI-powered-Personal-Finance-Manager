import { useMemo, useState } from 'react'
import { useMutation, useQuery } from '@apollo/client'
import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { z } from 'zod'
import { CalendarDays, Plus, WalletCards } from 'lucide-react'
import PageHeader from '../components/PageHeader'
import EmptyState from '../components/EmptyState'
import Loading from '../components/Loading'
import { BUDGETS, CREATE_BUDGET, DASHBOARD } from '../graphql/operations'
import { formatCurrency, formatDate } from '../utils/format'

type Budget = { id: string; name: string; amount: string; spent: string; utilization: string; currency: string; periodStart: string; periodEnd: string }
const schema = z.object({ name: z.string().trim().min(2, 'Give this budget a name'), amount: z.string().regex(/^\d+(\.\d{1,2})?$/, 'Enter a valid amount').refine(value => Number(value) > 0, 'Budget must be greater than zero'), periodStart: z.string(), periodEnd: z.string() })
type Values = z.infer<typeof schema>
const monthRange = () => { const today = new Date(); const start = new Date(today.getFullYear(), today.getMonth(), 1); const end = new Date(today.getFullYear(), today.getMonth() + 1, 0); return { start: start.toISOString().slice(0, 10), end: end.toISOString().slice(0, 10) } }

export default function BudgetsPage() {
  const [showForm, setShowForm] = useState(false)
  const range = useMemo(monthRange, [])
  const { data, loading, error } = useQuery<{ budgets: Budget[] }>(BUDGETS, { fetchPolicy: 'cache-and-network' })
  const [create, state] = useMutation(CREATE_BUDGET, { refetchQueries: [BUDGETS, DASHBOARD], awaitRefetchQueries: true })
  const { register, handleSubmit, reset, formState: { errors } } = useForm<Values>({ resolver: zodResolver(schema), defaultValues: { name: 'Monthly spending plan', amount: '', periodStart: range.start, periodEnd: range.end } })
  const submit = handleSubmit(async values => { await create({ variables: { ...values, currency: 'INR' } }); reset({ name: 'Monthly spending plan', amount: '', periodStart: range.start, periodEnd: range.end }); setShowForm(false) })
  if (loading && !data) return <Loading label="Loading your budgets…" />
  const active = data?.budgets.filter(item => new Date(item.periodEnd) >= new Date()) ?? []
  const totalPlanned = active.reduce((sum, item) => sum + Number(item.amount), 0)
  const totalSpent = active.reduce((sum, item) => sum + Number(item.spent), 0)
  return <div><PageHeader eyebrow="INTENTION, NOT RESTRICTION" title="Budgets" description="Give your spending a plan that still leaves room for life." action={<button className="button button-primary" onClick={() => setShowForm(!showForm)}><Plus size={16} /> Create a budget</button>} />
    <section className="budget-summary-strip"><div><span>Planned this period</span><b>{formatCurrency(totalPlanned)}</b></div><div><span>Spent so far</span><b>{formatCurrency(totalSpent)}</b></div><div><span>Still available</span><b className={totalPlanned - totalSpent < 0 ? 'amount-negative' : 'amount-income'}>{formatCurrency(Math.max(totalPlanned - totalSpent, 0))}</b></div><span className="summary-icon"><CalendarDays size={20} /></span></section>
    {showForm && <section className="panel form-panel"><div className="panel-heading"><div><span className="panel-eyebrow">A PLAN THAT FITS</span><h2>Set a budget period</h2><p>Spending progress is calculated from your recorded expenses.</p></div></div><form className="data-form budget-form" onSubmit={submit} noValidate><label>Budget name<input {...register('name')} placeholder="Monthly spending plan" />{errors.name && <span className="field-error">{errors.name.message}</span>}</label><label>Total amount (₹)<input inputMode="decimal" {...register('amount')} placeholder="50000" />{errors.amount && <span className="field-error">{errors.amount.message}</span>}</label><label>Period starts<input type="date" {...register('periodStart')} /></label><label>Period ends<input type="date" {...register('periodEnd')} /></label><button className="button button-primary" disabled={state.loading}>{state.loading ? 'Creating…' : 'Create budget'}</button>{state.error && <span className="field-error">{state.error.message}</span>}</form></section>}
    {error && <div className="error-inline">We couldn’t refresh your budgets. {error.message}</div>}
    {data?.budgets.length ? <div className="budget-card-grid">{data.budgets.map(budget => { const percent = Number(budget.utilization); const remaining = Number(budget.amount) - Number(budget.spent); const exceeded = percent > 100; return <article className="panel budget-card" key={budget.id}><div className="budget-card-heading"><span className="budget-card-icon"><WalletCards size={18} /></span><span className={`status-pill ${exceeded ? 'status-over' : percent >= 80 ? 'status-watch' : 'status-good'}`}>{exceeded ? 'Over plan' : percent >= 80 ? 'Near limit' : 'On track'}</span></div><h2>{budget.name}</h2><p className="budget-dates">{formatDate(budget.periodStart)} — {formatDate(budget.periodEnd)}</p><div className="budget-large-amount">{formatCurrency(budget.spent, budget.currency)}<span> of {formatCurrency(budget.amount, budget.currency)}</span></div><div className="progress-track budget-progress"><i className={percent >= 80 ? 'progress-warning' : ''} style={{ width: `${Math.min(percent, 100)}%` }} /></div><div className="budget-card-footer"><span>{Math.round(percent)}% used</span><b className={remaining < 0 ? 'amount-negative' : ''}>{remaining < 0 ? `${formatCurrency(Math.abs(remaining))} over` : `${formatCurrency(remaining)} left`}</b></div>{percent >= 80 && <div className={`budget-alert ${exceeded ? 'budget-alert-over' : ''}`}>{exceeded ? 'This plan has been exceeded. Consider reviewing your spending.' : 'You’ve passed 80% of your plan for this period.'}</div>}</article> })}</div> : <section className="panel empty-panel"><EmptyState icon={WalletCards} title="No budget yet — no pressure" copy="Create an overall monthly plan. FinanceAI will compare it with your actual expenses." action={<button className="button button-primary" onClick={() => setShowForm(true)}><Plus size={15} /> Make a plan</button>} /></section>}
  </div>
}
