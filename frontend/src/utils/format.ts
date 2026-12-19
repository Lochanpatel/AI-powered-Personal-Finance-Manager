export function formatCurrency(amount: string | number, currency = 'INR') {
  const numeric = typeof amount === 'number' ? amount : Number(amount)
  return new Intl.NumberFormat('en-IN', { style: 'currency', currency, maximumFractionDigits: 0 }).format(Number.isFinite(numeric) ? numeric : 0)
}

export function formatMonth(month: string) {
  return new Date(`${month}-01T00:00:00`).toLocaleDateString('en-IN', { month: 'short' })
}

export function formatDate(value: string) {
  return new Date(value).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })
}
