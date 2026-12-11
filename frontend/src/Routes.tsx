import { lazy, Suspense, useEffect, useState } from 'react';
import { BrowserRouter, Link, Navigate, NavLink, Outlet, Route, Routes, useLocation, useOutletContext } from 'react-router-dom';
import { QueryClientProvider, useQueryClient } from '@tanstack/react-query';
import { ErrorNotice } from './components/Feedback';
import { AccountPage, Home, LegalPage, PublicLayout } from './customer/Public';
import { Finances, Records } from './customer/Records';
import { Dashboard, Onboarding, ProfilePage, SecurityPage } from './customer/Workspace';
import { type Profile, useCustomerQuery } from './customer/api';
import { useHousingCatalog } from './customer/market';
import { clearSessionData, queryClient, sessionChannel, sessionKey, useSession, useSessionAction } from './customer/session';
import type { Session } from './simulator/api';
import './simulator/simulator.css';
import './customer/customer.css';

const Simulator = lazy(() => import('./App'));
const Housing = lazy(() => import('./customer/Housing'));
const ClassroomDemo = lazy(() => import('./simulator/ClassroomDemo'));

type WorkspaceContext = { session: Session; profile: Profile; hasHousing: boolean };
const pages = [
  ['Dashboard', '/app'], ['Simulator', '/app/simulator'], ['Housing Explorer', '/app/housing'],
  ['My finances', '/app/finances'], ['Goals', '/app/goals'], ['Saved scenarios', '/app/saved'],
  ['Profile & settings', '/app/profile'],
] as const;

function Protected() {
  const session = useSession();
  const location = useLocation();
  if (session.isPending) return <p className="workspace" role="status">Checking your session…</p>;
  if (session.isError) return <PublicLayout><div className="public-copy">
    <ErrorNotice message={session.error.message}/>
    <button className="button secondary" onClick={() => void session.refetch()}>Try again</button>
  </div></PublicLayout>;
  if (!session.data?.authenticated || !session.data.user) {
    return <Navigate to={`/login?next=${encodeURIComponent(location.pathname + location.search)}`} replace/>;
  }
  return <WorkspaceShell key={session.data.user.id} session={session.data}/>;
}

function WorkspaceShell({ session }: { session: Session }) {
  const profile = useCustomerQuery<Profile>(session, 'profile');
  const { hasHousing } = useHousingCatalog(profile.data?.onboarding_state === 'complete');
  const signOut = useSessionAction();
  const [signedOut, setSignedOut] = useState(false);
  const location = useLocation();
  const client = useQueryClient();
  useEffect(() => () => {
    const id = session.user?.id;
    const own = { predicate: (query: { queryKey: readonly unknown[] }) =>
      ['customer', 'saved-scenarios'].includes(String(query.queryKey[0])) && query.queryKey[1] === id };
    void client.cancelQueries(own);
    client.removeQueries(own);
  }, [client, session.user?.id]);
  async function logout() {
    try {
      await signOut.mutateAsync({ kind: 'logout', owner: session.user?.id });
      setSignedOut(true);
      window.location.replace('/');
    } catch {
      // Keep the workspace available when server logout fails.
    }
  }
  if (signedOut) return <Navigate to="/" replace/>;
  if (profile.isPending) return <p className="workspace" role="status">Loading your workspace…</p>;
  if (profile.isError) return <div className="workspace"><ErrorNotice message={profile.error.message}/>
    <button className="button secondary" onClick={() => void profile.refetch()}>Try again</button>
    <button className="button secondary" onClick={() => void logout()}>Sign out</button></div>;
  if (profile.data.onboarding_state !== 'complete' && location.pathname !== '/app/onboarding') {
    return <Navigate to="/app/onboarding" replace state={{ returnTo: location.pathname + location.search }}/>;
  }
  if (profile.data.onboarding_state === 'complete' && location.pathname === '/app/onboarding') {
    const requested = (location.state as { returnTo?: string } | null)?.returnTo;
    const pathname = requested?.split('?')[0];
    const returnTo = pathname === '/app/security' || pathname === '/app/settings' || pages.some(([, path]) => path === pathname) ?
      requested ?? '/app' : '/app';
    return <Navigate to={returnTo} replace/>;
  }
  return <div className="northstar">
    <a className="skip-link" href="#workspace-content">Skip to workspace content</a>
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark" aria-hidden="true">✦</div><div><strong>Northstar</strong><span>Financial planning</span></div></div>
      <nav className="workspace-nav" aria-label="Workspace">
        {profile.data.onboarding_state === 'complete' ? pages
          .map(([label, path]) => <NavLink key={path} to={path} end>{label}</NavLink>) :
          <NavLink to="/app/onboarding">Onboarding</NavLink>}
      </nav>
    </aside>
    <div className="main-shell">
      <header className="topbar"><strong>Workspace</strong>
        <button className="button secondary small" onClick={() => void logout()} disabled={signOut.isPending}>Sign out</button>
      </header>
      <main id="workspace-content" className="workspace">
        <ErrorNotice message={signOut.error?.message ?? ''}/>
        <Suspense fallback={<p role="status">Loading…</p>}>
          <Outlet context={{ session, profile: profile.data, hasHousing } satisfies WorkspaceContext}/>
        </Suspense>
      </main>
    </div>
  </div>;
}

function Page({ name }: { name: string }) {
  const { session, profile, hasHousing } = useOutletContext<WorkspaceContext>();
  switch (name) {
    case 'onboarding': return <Onboarding session={session} profile={profile}/>;
    case 'profile': return <ProfilePage session={session} profile={profile}/>;
    case 'security': return <SecurityPage session={session}/>;
    case 'finances': return <Finances session={session} timezone={profile.timezone}/>;
    case 'goals': return <><h1>My goals</h1><Records session={session} resource="goals"/></>;
    case 'simulator': return <Simulator defaultHorizon={profile.default_horizon_months} hasHousing={hasHousing}/>;
    case 'housing': return <Housing session={session} defaultHorizon={profile.default_horizon_months}/>;
    default: return <Dashboard session={session} profile={profile} hasHousing={hasHousing}/>;
  }
}

export default function Application() {
  useEffect(() => {
    if (!('BroadcastChannel' in window)) return;
    const channel = new BroadcastChannel(sessionChannel);
    channel.onmessage = event => {
      if (event.data !== 'changed') return;
      void clearSessionData(queryClient).then(() => queryClient.resetQueries({ queryKey: sessionKey }));
    };
    return () => channel.close();
  }, []);
  return <QueryClientProvider client={queryClient}><BrowserRouter><Routes>
    <Route path="/" element={<Home/>}/>
    <Route path="/example" element={<Suspense fallback={<p className="workspace" role="status">Loading example…</p>}><ClassroomDemo/></Suspense>}/>
    <Route path="/login" element={<AccountPage key="login" kind="login"/>}/>
    <Route path="/signup" element={<AccountPage key="signup" kind="signup"/>}/>
    <Route path="/forgot-password" element={<AccountPage key="forgot" kind="forgot"/>}/>
    <Route path="/reset-password" element={<AccountPage key="reset" kind="reset"/>}/>
    <Route path="/about" element={<LegalPage kind="about"/>}/>
    <Route path="/privacy" element={<LegalPage kind="privacy"/>}/>
    <Route path="/terms" element={<LegalPage kind="terms"/>}/>
    <Route path="/app" element={<Protected/>}>
      <Route index element={<Page name="dashboard"/>}/>
      {['onboarding', 'profile', 'security', 'finances', 'goals', 'housing'].map(name =>
        <Route key={name} path={name} element={<Page key={name} name={name}/>}/>)}
      <Route path="settings" element={<Navigate to="/app/profile" replace/>}/>
      <Route path="simulator" element={<Page name="simulator"/>}/>
      <Route path="saved" element={<Page name="simulator"/>}/>
    </Route>
    <Route path="/settings" element={<Navigate to="/app/profile" replace/>}/>
    {['simulator', 'housing', 'finances', 'goals', 'saved', 'onboarding'].map(path =>
      <Route key={path} path={path} element={<Navigate to={`/app/${path}`} replace/>}/>)}
    <Route path="*" element={<PublicLayout><div className="public-copy"><h1>Page not found</h1><Link to="/">Return home</Link></div></PublicLayout>}/>
  </Routes></BrowserRouter></QueryClientProvider>;
}
