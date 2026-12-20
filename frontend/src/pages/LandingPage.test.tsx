import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'
import LandingPage from './LandingPage'

describe('LandingPage', () => {
  it('explains the product and offers account creation', () => {
    render(<BrowserRouter><LandingPage /></BrowserRouter>)
    expect(screen.getByRole('heading', { name: /make room for the life you want/i })).toBeInTheDocument()
    expect(screen.getAllByRole('link', { name: /get started/i }).length).toBeGreaterThan(0)
  })
})
