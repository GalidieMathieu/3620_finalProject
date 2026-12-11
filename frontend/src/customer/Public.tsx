import { useEffect, useState, type FormEvent } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { ErrorNotice } from '../components/Feedback';
import { Field } from '../components/FinancialFields';
import { useAccountAction, useSession, useSessionAction } from './session';
import { exampleKind } from '../simulator/examples';

export function PublicLayout({ children }: { children: React.ReactNode }) {
  return <div className="public-layout">
    <a className="skip-link" href="#public-content">Skip to content</a>
    <header className="public-header">
      <Link to="/" className="public-brand"><span aria-hidden="true">✦</span> Northstar</Link>
      <nav aria-label="Public navigation"><Link to="/about">About</Link><Link to="/login">Sign in</Link>
        <Link className="button primary small" to="/signup">Get started</Link></nav>
    </header>
    <main id="public-content" className="public-content">{children}</main>
    <footer className="public-footer"><strong>Northstar</strong>
      <nav aria-label="Footer"><Link to="/about">About</Link><Link to="/privacy">Privacy</Link><Link to="/terms">Terms</Link></nav>
    </footer>
  </div>;
}

export function Home() {
  const { data: session, isError } = useSession();
  return <PublicLayout>
    <section className="public-hero">
      <div><p className="public-eyebrow">Personal finance for northern Utah</p>
        <h1>Make your next financial decision with a plan.</h1>
        <p>Build a clear picture of your money, then compare what happens if you keep renting, buy a home, pay down debt, or invest.</p>
        <div className="public-actions"><Link className="button primary" to="/example">Try an example</Link>
          <Link className="button secondary" to="/signup">Get started</Link></div></div>
      <div className="hero-summary"><h2>One starting point. Different choices.</h2>
        <ul><li><strong>What can I afford now?</strong><span>Use your own income, expenses, savings and debt.</span></li>
          <li><strong>What if I wait to buy?</strong><span>Compare purchase dates and see how cash and equity change.</span></li>
          <li><strong>What assumptions changed?</strong><span>Save the scenario and return to the inputs you used.</span></li></ul></div>
    </section>
    {isError && <section className="public-feature" role="alert">
      <h2>Northstar needs attention</h2>
      <p>The application could not reach its server. Check Docker Desktop and the container logs, then refresh this page.</p>
    </section>}
    {session?.authenticated && <section className="public-feature">
      <h2>Research data</h2>
      <p>Check data availability and installation status in Housing Explorer.</p>
      <Link className="button secondary" to="/app/housing">Open Housing Explorer</Link>
    </section>}
    <section className="public-feature"><h2>How Northstar works</h2>
      <div className="public-grid">
        <article className="surface"><h3>Build your financial picture</h3><p>Track recurring cash flow, account balances and goals in a private workspace.</p></article>
        <article className="surface"><h3>Explore housing and savings</h3><p>Compare rent, mortgage and investment assumptions. Review eligible Utah market history when available.</p></article>
        <article className="surface"><h3>Review the tradeoffs</h3><p>Compare liquidity, debt and net worth over time. Northstar shows how your assumptions affect each scenario.</p></article>
      </div></section>
  </PublicLayout>;
}

export function LegalPage({ kind }: { kind: 'about' | 'privacy' | 'terms' }) {
  const content = {
    about: ['About Northstar', 'Northstar is a financial planning application focused on northern Utah. It uses the financial details and assumptions you enter to compare possible outcomes over time.'],
    privacy: ['Privacy', 'Northstar uses a session cookie to keep you signed in and a security cookie to protect account changes. Your financial entries and saved scenarios are stored with your account. Production privacy and retention terms require owner and legal review before public launch.'],
    terms: ['Terms', 'Northstar’s scenarios are planning estimates based on the inputs and assumptions you choose. They do not guarantee future results. Terms of service require owner and legal review before public launch.'],
  }[kind];
  return <PublicLayout><article className="public-copy"><h1>{content[0]}</h1><p>{content[1]}</p></article></PublicLayout>;
}

type AccountKind = 'login' | 'signup' | 'forgot' | 'reset';

export function AccountPage({ kind }: { kind: AccountKind }) {
  const sessionAction = useSessionAction();
  const { data: session } = useSession();
  const accountAction = useAccountAction(kind === 'forgot' ? 'password/request' : 'password/reset');
  const navigate = useNavigate();
  const location = useLocation();
  const [[userId, token]] = useState(() => location.hash.slice(1).split('/'));
  const [status, setStatus] = useState('');
  const [error, setError] = useState('');
  const signup = kind === 'signup';
  const login = kind === 'login';
  const forgot = kind === 'forgot';
  const reset = kind === 'reset';
  const pending = sessionAction.isPending || accountAction.isPending;
  const title = { login: 'Sign in', signup: 'Create your account', forgot: 'Reset your password', reset: 'Choose a new password' }[kind];
  useEffect(() => {
    if (reset && location.hash) navigate('/reset-password', { replace: true });
  }, [reset, location.hash, navigate]);
  function destination() {
    const next = new URLSearchParams(location.search).get('next');
    if (!next) return '/app';
    if (next === '/app' || /^\/app\/[a-z-]+$/.test(next)) return next;
    const [pathname, search] = next.split('?');
    if (pathname === '/app/simulator' && new URLSearchParams(search).get('buy') === '1') return '/app/simulator?buy=1';
    const example = pathname === '/app/simulator' && exampleKind(search);
    if (!example) return '/app';
    const draft = new URLSearchParams(search).get('draft') === '1';
    return '/app/simulator?example=' + example + (draft ? '&draft=1' : '');
  }
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const field = (name: string) => String(form.get(name) ?? '');
    setError(''); setStatus('');
    try {
      if (login || signup) {
        await sessionAction.mutateAsync(login ?
          { kind: 'login', data: { username: field('username'), password: field('password') } } :
          { kind: 'register', data: { username: field('username'), email: field('email'), preferred_name: field('preferred_name'),
            password1: field('password'), password2: field('confirm') } });
        navigate(destination(), { replace: true });
      } else {
        const result = await accountAction.mutateAsync(forgot ? { username: field('username'), email: field('email') } :
          { user_id: userId ?? '', token: token ?? '', password1: field('password'), password2: field('confirm') });
        setStatus(result.detail ?? 'Request complete.');
        accountAction.reset();
      }
    } catch (problem) {
      setError(problem instanceof Error ? problem.message : 'The request could not be completed.');
      sessionAction.reset(); accountAction.reset();
    }
  }
  async function openClassroom() {
    setError('');
    try {
      await sessionAction.mutateAsync({ kind: 'classroom' });
      navigate('/app/saved', { replace: true });
    } catch (problem) {
      setError(problem instanceof Error ? problem.message : 'Classroom sign-in failed.');
      sessionAction.reset();
    }
  }
  return <PublicLayout><section className="surface account-card">
    <h1>{title}</h1>
    {forgot && <p>Enter the username and email address for your account.</p>}
    <ErrorNotice message={error}/>
    {status ? <><p role="status">{status}</p><Link to="/login">Back to sign in</Link></> :
      <form className="stack-form" onSubmit={submit}>
        {!reset && <Field label="Username"><input name="username" autoComplete="username" maxLength={150} required/></Field>}
        {(signup || forgot) && <Field label="Email"><input name="email" type="email" autoComplete="email" maxLength={254} required/></Field>}
        {signup && <Field label="Display name"><input name="preferred_name" autoComplete="nickname" maxLength={150} required/></Field>}
        {!forgot && <Field label="Password"><input name="password" type="password" autoComplete={login ? 'current-password' : 'new-password'} maxLength={1024} required/></Field>}
        {(signup || reset) && <Field label="Confirm password"><input name="confirm" type="password" autoComplete="new-password" maxLength={1024} required/></Field>}
        <button className="button primary" disabled={pending}>{pending ? 'Working…' : forgot ? 'Send reset link' : reset ? 'Update password' : title}</button>
      </form>}
    {login && <p><Link to="/forgot-password">Forgot password?</Link> · <Link to="/signup">Create an account</Link></p>}
    {login && session?.classroom_available &&
      <button className="button secondary" type="button" disabled={pending} onClick={() => void openClassroom()}>
        Use classroom account
      </button>}
    {signup && <p>Already have an account? <Link to="/login">Sign in</Link></p>}
  </section></PublicLayout>;
}
