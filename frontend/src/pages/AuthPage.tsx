import { useState } from 'react'
import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { z } from 'zod'
import { ArrowLeft, ArrowRight, Eye, EyeOff, ShieldCheck, Sparkles } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

type Mode = 'login' | 'register'
const schema = z.object({ name: z.string().trim().min(2, 'Please enter your name').optional(), email: z.string().email('Enter a valid email address'), password: z.string().min(10, 'Use at least 10 characters') })
type Values = z.infer<typeof schema>

export default function AuthPage({ mode }: { mode: Mode }) {
  const registerMode = mode === 'register'
  const navigate = useNavigate()
  const { signIn, signUp } = useAuth()
  const [visible, setVisible] = useState(false)
  const [serverError, setServerError] = useState('')
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<Values>({ resolver: zodResolver(schema) })
  const submit = handleSubmit(async values => {
    setServerError('')
    try {
      if (registerMode) await signUp(values.name ?? '', values.email, values.password)
      else await signIn(values.email, values.password)
      navigate('/app')
    } catch (error) {
      setServerError(error instanceof Error ? error.message.replace(/^.*?: /, '') : 'We couldn’t complete that request. Please try again.')
    }
  })
  return <div className="auth-layout"><section className="auth-visual"><Link to="/" className="brand auth-brand"><span className="brand-mark"><Sparkles size={18} /></span><span>finance<span className="brand-ai">ai</span></span></Link><div className="auth-visual-content"><span className="auth-kicker"><span /> A little more in control</span><h2>Your money has a story.<br /><span>Let’s make it a good one.</span></h2><p>A calmer, clearer way to understand where you are — and where you’re going.</p><div className="auth-quote"><div className="quote-stars">✦ ✦ ✦</div><p>“Finally, my finances feel like something I understand — not something I avoid.”</p><div className="quote-person"><span className="quote-avatar">A</span><span><b>FinanceAI member</b><small>Building better money habits</small></span></div></div></div><div className="auth-visual-foot"><span>Private by design</span><span>·</span><span>Made for real life</span></div></section><section className="auth-form-side"><Link to="/" className="back-home"><ArrowLeft size={16} /> Back to home</Link><div className="auth-form-wrap"><span className="form-icon"><Sparkles size={19} /></span><span className="eyebrow">{registerMode ? 'GET STARTED' : 'WELCOME BACK'}</span><h1>{registerMode ? 'A clearer view starts here.' : 'Good to see you again.'}</h1><p className="auth-subtitle">{registerMode ? 'Create your private FinanceAI space in a few seconds.' : 'Sign in to pick up where you left off.'}</p><form onSubmit={submit} className="auth-form" noValidate>{registerMode && <label>Full name<input autoComplete="name" placeholder="Your name" {...register('name')} />{errors.name && <span className="field-error">{errors.name.message}</span>}</label>}<label>Email address<input type="email" autoComplete="email" placeholder="you@example.com" {...register('email')} />{errors.email && <span className="field-error">{errors.email.message}</span>}</label><label>Password<span className="password-field"><input type={visible ? 'text' : 'password'} autoComplete={registerMode ? 'new-password' : 'current-password'} placeholder="At least 10 characters" {...register('password')} /><button type="button" className="password-toggle" onClick={() => setVisible(!visible)} aria-label={visible ? 'Hide password' : 'Show password'}>{visible ? <EyeOff size={17} /> : <Eye size={17} />}</button></span>{errors.password && <span className="field-error">{errors.password.message}</span>}</label>{serverError && <div className="form-alert" role="alert">{serverError}</div>}<button className="button button-primary auth-submit" disabled={isSubmitting}>{isSubmitting ? 'One moment…' : registerMode ? 'Create your account' : 'Sign in'}<ArrowRight size={17} /></button></form><div className="auth-switch">{registerMode ? 'Already have an account?' : 'New to FinanceAI?'} <Link to={registerMode ? '/login' : '/register'}>{registerMode ? 'Sign in' : 'Create an account'}</Link></div><div className="auth-trust"><ShieldCheck size={15} /> Your financial details are private and encrypted in transit.</div></div><div className="auth-bottom-note">By continuing, you agree to our <a href="#terms">Terms</a> and <a href="#privacy">Privacy Policy</a>.</div></section></div>
}
