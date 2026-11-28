import type { Configuration, Page, Result, Saved, Timing } from './model';

export type Session = { authenticated: boolean; csrf_token: string };
const base = '/api/simulation/v1/';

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

async function request<T>(path: string, method = 'GET', csrf?: string, data?: unknown): Promise<T> {
  const headers = new Headers({ Accept: 'application/json' });
  if (csrf) headers.set('X-CSRFToken', csrf);
  if (data !== undefined) headers.set('Content-Type', 'application/json');
  let reply: Response;
  try {
    reply = await fetch(path, {
      method, headers, credentials: 'same-origin', cache: 'no-store',
      body: data === undefined ? undefined : JSON.stringify(data),
    });
  } catch {
    throw new RequestError(0, 'Northstar could not reach the server. Check the connection and try again.');
  }
  if (reply.status === 204) return undefined as T;
  const payload: unknown = await reply.json().catch(() => undefined);
  if (!reply.ok || payload === undefined) {
    const messages = errors(payload).slice(0, 12);
    throw new RequestError(reply.status, messages.join('\n') || (
      reply.status === 403 ? 'Sign in or refresh your session and try again.' :
      reply.status >= 500 || payload === undefined ? 'The Northstar API is unavailable. Try again shortly.' :
      'The server could not complete this request.'
    ));
  }
  return payload as T;
}

export const api = {
  session: () => request<Session>('/api/customer/session/'),
  signIn: (csrf: string, username: string, password: string) =>
    request<Session>('/api/customer/session/', 'POST', csrf, { username, password }),
  signOut: (csrf: string) => request<Session>('/api/customer/session/', 'DELETE', csrf),
  run: (csrf: string, data: Configuration) => request<Result>(base + 'preview/', 'POST', csrf, data),
  compare: (csrf: string, data: unknown) =>
    request<{ scenarios: Result[] }>(base + 'compare/', 'POST', csrf, data),
  timing: (csrf: string, data: unknown) => request<Timing>(base + 'purchase-timing/', 'POST', csrf, data),
  list: (page: number) => request<Page>(base + 'scenarios/?page=' + page),
  saved: (id: number, revision?: number) =>
    request<Saved>(base + 'scenarios/' + id + '/' + (revision ? 'revisions/' + revision + '/' : '')),
  save: (csrf: string, name: string, configuration: Configuration) =>
    request<Saved>(base + 'scenarios/', 'POST', csrf, { name, configuration }),
  update: (csrf: string, id: number, data: { name?: string; configuration?: Configuration }) =>
    request<Saved>(base + 'scenarios/' + id + '/', 'PATCH', csrf, data),
  duplicate: (csrf: string, id: number, name: string) =>
    request<Saved>(base + 'scenarios/' + id + '/duplicate/', 'POST', csrf, { name }),
  remove: (csrf: string, id: number) => request<void>(base + 'scenarios/' + id + '/', 'DELETE', csrf),
  replay: (csrf: string, id: number, revision?: number) =>
    request<Result>(base + 'scenarios/' + id + '/' + (revision ? 'revisions/' + revision + '/' : '') + 'run/', 'POST', csrf),
};
