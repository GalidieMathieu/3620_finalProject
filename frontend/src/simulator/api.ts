import type { Baseline, Configuration, Constraints, Home, Page, Purchase, Result, Saved, Timing } from './model';

export type AffordabilityInput = { baseline: Baseline; home: Home; constraints: Constraints };
export type AffordabilityEstimate = {
  maximum_price: string | null;
  purchase: Pick<Purchase, 'required_cash' | 'monthly_ownership_cost' | 'monthly_surplus' | 'warnings'>;
  at_limit: boolean;
};

export type Session = {
  authenticated: boolean; csrf_token: string; user?: { id: number; username: string } | null;
  classroom_available?: boolean;
};
const base = '/api/simulation/v1/';
export type ComparisonRow = { id: number; name: string; created_at?: string };
export type ComparisonDetail = ComparisonRow & { members: { scenario: Saved; result: Result }[] };
export type Sensitivity = { cases: { key: string; net_worth_difference: string; liquid_assets_difference: string;
  risk: { minimum_liquidity?: string | null } }[] };

export class RequestError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

function errors(value: unknown, field = ''): string[] {
  if (typeof value === 'string') return [field ? field + ' — ' + value : value];
  if (Array.isArray(value)) return value.flatMap(item => errors(item, field));
  if (value && typeof value === 'object') return Object.entries(value).flatMap(([name, item]) =>
    errors(item, [field, /^\d+$/.test(name) ? String(Number(name) + 1) : ['detail', 'non_field_errors'].includes(name) ? '' : name.replace(/_/g, ' ')].filter(Boolean).join(' / ')));
  return [];
}

export function request<T>(path: string, method?: string, csrf?: string, data?: unknown, signal?: AbortSignal, owner?: number): Promise<T>;
export function request(path: string, method: string, csrf: string, data: unknown, signal: AbortSignal | undefined, owner: number | undefined, responseType: 'blob'): Promise<Blob>;
export async function request<T>(path: string, method = 'GET', csrf?: string, data?: unknown, signal?: AbortSignal, owner?: number, responseType?: 'blob'): Promise<T | Blob> {
  const headers = new Headers({ Accept: 'application/json' });
  if (csrf) headers.set('X-CSRFToken', csrf);
  if (owner !== undefined) headers.set('X-Northstar-Session-User', String(owner));
  if (data !== undefined) headers.set('Content-Type', 'application/json');
  let reply: Response;
  try {
    reply = await fetch(path, {
      method, headers, credentials: 'same-origin', cache: 'no-store', signal,
      body: data === undefined ? undefined : JSON.stringify(data),
    });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new RequestError(0, 'Northstar could not reach the server. Check the connection and try again.');
  }
  if (reply.status === 204) return undefined as T;
  if (reply.ok && responseType === 'blob') return reply.blob();
  const payload: unknown = await reply.json().catch(() => undefined);
  if (!reply.ok || payload === undefined) {
    const messages = reply.status < 500 ? errors(payload).slice(0, 12) : [];
    throw new RequestError(reply.status, messages.join('\n') || (
      reply.status === 403 ? 'Sign in or refresh your session and try again.' :
      reply.status >= 500 || payload === undefined ? 'The Northstar API is unavailable. Try again shortly.' :
      'The server could not complete this request.'
    ));
  }
  return payload as T;
}

export const api = {
  session: (signal?: AbortSignal) => request<Session>('/api/customer/session/', 'GET', undefined, undefined, signal),
  signIn: (csrf: string, username: string, password: string) =>
    request<Session>('/api/customer/session/', 'POST', csrf, { username, password }),
  signOut: (csrf: string, owner?: number) =>
    request<Session>('/api/customer/session/', 'DELETE', csrf, undefined, undefined, owner),
  run: (csrf: string, data: Configuration, owner?: number) =>
    request<Result>(base + 'preview/', 'POST', csrf, data, undefined, owner),
  compare: (csrf: string, data: unknown, owner?: number) =>
    request<{ scenarios: Result[] }>(base + 'compare/', 'POST', csrf, data, undefined, owner),
  timing: (csrf: string, data: unknown, owner?: number) =>
    request<Timing>(base + 'purchase-timing/', 'POST', csrf, data, undefined, owner),
  affordability: (csrf: string, data: AffordabilityInput, owner?: number) =>
    request<AffordabilityEstimate>(base + 'affordability/', 'POST', csrf, data, undefined, owner),
  sensitivity: (csrf: string, data: unknown, owner?: number) =>
    request<Sensitivity>(base + 'sensitivity/', 'POST', csrf, data, undefined, owner),
  comparisons: (page: number, signal?: AbortSignal, owner?: number) =>
    request<Omit<Page, 'results'> & { results: ComparisonRow[] }>(base + 'comparisons/?page=' + page,
      'GET', undefined, undefined, signal, owner),
  comparison: (id: number, signal?: AbortSignal, owner?: number) =>
    request<ComparisonDetail>(base + 'comparisons/' + id + '/', 'GET', undefined, undefined, signal, owner),
  saveComparison: (csrf: string, data: unknown, owner?: number) =>
    request<ComparisonRow>(base + 'comparisons/', 'POST', csrf, data, undefined, owner),
  removeComparison: (csrf: string, id: number, owner?: number) =>
    request<void>(base + 'comparisons/' + id + '/', 'DELETE', csrf, undefined, undefined, owner),
  list: (page: number, signal?: AbortSignal, owner?: number) =>
    request<Page>(base + 'scenarios/?page=' + page, 'GET', undefined, undefined, signal, owner),
  saved: (id: number, revision?: number, signal?: AbortSignal, owner?: number) =>
    request<Saved>(base + 'scenarios/' + id + '/' + (revision ? 'revisions/' + revision + '/' : ''), 'GET', undefined, undefined, signal, owner),
  save: (csrf: string, name: string, configuration: Configuration, owner?: number) =>
    request<Saved>(base + 'scenarios/', 'POST', csrf, { name, configuration }, undefined, owner),
  update: (csrf: string, id: number, data: { name?: string; configuration?: Configuration }, owner?: number) =>
    request<Saved>(base + 'scenarios/' + id + '/', 'PATCH', csrf, data, undefined, owner),
  duplicate: (csrf: string, id: number, name: string, owner?: number) =>
    request<Saved>(base + 'scenarios/' + id + '/duplicate/', 'POST', csrf, { name }, undefined, owner),
  remove: (csrf: string, id: number, owner?: number) =>
    request<void>(base + 'scenarios/' + id + '/', 'DELETE', csrf, undefined, undefined, owner),
  replay: (csrf: string, id: number, revision?: number, owner?: number) =>
    request<Result>(base + 'scenarios/' + id + '/' + (revision ? 'revisions/' + revision + '/' : '') + 'run/', 'POST', csrf, undefined, undefined, owner),
};
