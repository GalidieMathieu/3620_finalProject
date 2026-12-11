import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { ErrorNotice } from '../components/Feedback';
import { request, RequestError, type Session } from '../simulator/api';

const endpoint = '/api/market-data/install/';
const activePhases = new Set(['queued', 'checking', 'download', 'extract', 'import']);
type InstallStatus = {
  installed: boolean; tables_on_disk: boolean; evidence_on_disk: boolean;
  automatic_available: boolean; download_url: string; download_bytes: number; phase: string; message: string; progress: number | null;
};

export function MarketDataInstall({ session }: { session: Session }) {
  const client = useQueryClient();
  const owner = session.user?.id;
  const queryKey = ['customer', owner, 'market-data-install'] as const;
  const status = useQuery({
    queryKey,
    queryFn: ({ signal }) => request<InstallStatus>(endpoint, 'GET', undefined, undefined, signal, owner),
    refetchInterval: query => query.state.data?.installed ? false : 3000,
    retry: false,
  });
  const install = useMutation({
    mutationFn: () => request(endpoint, 'POST', session.csrf_token, {}, undefined, owner),
    onSuccess: () => {
      client.setQueryData<InstallStatus>(queryKey, previous => previous && { ...previous, phase: 'queued', progress: 0 });
      return client.invalidateQueries({ queryKey });
    },
  });
  if (status.error instanceof RequestError && status.error.status === 404) return null;
  const info = status.data;
  if (!info) return status.isError ? <ErrorNotice message={status.error.message}/> : null;
  if (info.installed) return <p className="field-note">Research tables are installed. Market history appears when an eligible release is published.</p>;
  const active = activePhases.has(info.phase);
  const localFiles = info.tables_on_disk && info.evidence_on_disk;
  return <details className="surface workspace-panel market-install">
    <summary>Install research data</summary>
    <div className="disclosure-body">
      <p>{localFiles ? 'The local tables and evidence index are available for import.' :
        'A fresh database needs the complete portable data.zip.'}</p>
      <p className="field-note">
        Allow about 1–3 hours for setup{!localFiles && ', plus download time'} and approximately 55 GiB of free disk space.
        {!localFiles && info.download_bytes > 0 && <> The download is {(info.download_bytes / 1024 ** 3).toFixed(1)} GiB.</>}
        {' '}Keep at least 40 GiB free after extraction for PostgreSQL.
      </p>
      <div className="public-actions">
        {info.download_url && <a className="button secondary" href={info.download_url} target="_blank" rel="noreferrer">Open data.zip in Drive</a>}
        <button type="button" className="button primary" disabled={!info.automatic_available || (!localFiles && !info.download_url) || active || install.isPending}
          onClick={() => install.mutate()}>{localFiles ? 'Install local data' : 'Download and install'}</button>
        <Link to="/example">Open the example without installing data</Link>
      </div>
      {active && <div className="form-stack" role="status">
        <label className="field">Installation progress<progress max={100} value={info.progress ?? undefined}/></label>
        <span>{info.phase === 'queued' ? 'Waiting for the installer…' : info.message}</span>
      </div>}
      <ErrorNotice message={install.error?.message ?? (info.phase === 'failed' ? info.message : '')}/>
      {info.phase === 'interrupted' && <p role="status">Installer stopped. Restart the worker to resume the pending request.</p>}
      <details className="disclosure">
        <summary>Manual import and automatic setup</summary>
        <div className="disclosure-body">
          <p>For a manual import, extract the complete ZIP into the Northstar folder so it contains <code>data/sql_ready/v1</code>, then run:</p>
          <pre><code>python scripts/install_market_data.py</code></pre>
          <p>For automatic installation, configure the portable archive and your operator username in <code>.env</code>, then restart with <code>scripts/start.ps1</code>.</p>
        </div>
      </details>
    </div>
  </details>;
}
