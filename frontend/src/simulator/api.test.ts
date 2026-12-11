import { afterEach, expect, test, vi } from 'vitest';
import { api, RequestError } from './api';

afterEach(() => vi.unstubAllGlobals());

test('private mutations send session credentials and CSRF without coercing decimal strings', async () => {
  const fetch = vi.fn().mockResolvedValue(new Response('{"id":7}', { status: 200 }));
  vi.stubGlobal('fetch', fetch);
  await api.update('synthetic-csrf', 7, { name: 'Scenario 123.45' });
  const [path, init] = fetch.mock.calls[0];
  expect(path).toBe('/api/simulation/v1/scenarios/7/');
  expect(init.method).toBe('PATCH');
  expect(init.credentials).toBe('same-origin');
  expect(init.headers.get('X-CSRFToken')).toBe('synthetic-csrf');
  expect(JSON.parse(init.body)).toEqual({ name: 'Scenario 123.45' });
});

test.each([403, 409, 429])('server failure %i remains a typed error', async (status) => {
  vi.stubGlobal(
    'fetch',
    vi.fn().mockResolvedValue(new Response('{"detail":"Synthetic failure"}', { status })),
  );
  await expect(api.list(1)).rejects.toMatchObject({ status, message: 'Synthetic failure' });
});

test('server errors hide internal details', async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn().mockResolvedValue(new Response('{"detail":"Internal detail"}', { status: 500 })),
  );
  await expect(api.list(1)).rejects.toMatchObject({
    status: 500,
    message: 'The Northstar API is unavailable. Try again shortly.',
  });
});

test('private queries forward the abort signal and expected session owner', async () => {
  const fetch = vi.fn().mockResolvedValue(new Response('{"results":[]}', { status: 200 }));
  const controller = new AbortController();
  vi.stubGlobal('fetch', fetch);
  await api.list(1, controller.signal, 42);
  expect(fetch.mock.calls[0][1].signal).toBe(controller.signal);
  expect(fetch.mock.calls[0][1].headers.get('X-Northstar-Session-User')).toBe('42');
});

test('malformed replies and offline requests never become demo success', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('<html>unavailable</html>')));
  await expect(api.list(1)).rejects.toBeInstanceOf(RequestError);
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('offline')));
  await expect(api.list(1)).rejects.toMatchObject({ status: 0 });
});

test('a successful delete handles an empty response', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(null, { status: 204 })));
  await expect(api.remove('synthetic-csrf', 7)).resolves.toBeUndefined();
});
