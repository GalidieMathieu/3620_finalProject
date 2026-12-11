import { QueryClient, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api, request, RequestError, type Session } from '../simulator/api';

export const sessionKey = ['auth', 'session'] as const;
export const sessionChannel = 'northstar-session';

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      gcTime: 5 * 60_000,
      retry: (count, error) => count < 1 && error instanceof RequestError &&
        (error.status === 0 || error.status >= 500),
    },
    mutations: { retry: false },
  },
});

export function useSession() {
  return useQuery({
    queryKey: sessionKey,
    queryFn: ({ signal }) => api.session(signal),
    staleTime: 0,
    refetchInterval: 60_000,
  });
}

export async function clearSessionData(client: QueryClient) {
  await client.cancelQueries();
  client.removeQueries({ predicate: query => query.queryKey[0] !== 'auth' });
  client.getMutationCache().clear();
}

export async function commitSession(client: QueryClient, session: Session) {
  await clearSessionData(client);
  client.setQueryData(sessionKey, session);
  if (typeof window !== 'undefined' && 'BroadcastChannel' in window) {
    const channel = new BroadcastChannel(sessionChannel);
    channel.postMessage('changed');
    channel.close();
  }
}

type Credentials = { username: string; password: string };
type Registration = { username: string; email: string; preferred_name: string; password1: string; password2: string };
type SessionAction =
  | { kind: 'login'; data: Credentials }
  | { kind: 'classroom' }
  | { kind: 'register'; data: Registration }
  | { kind: 'logout'; owner?: number };

export function useSessionAction() {
  const client = useQueryClient();
  return useMutation({
    scope: { id: 'session' },
    gcTime: 0,
    mutationFn: async (action: SessionAction) => {
      const { csrf_token: csrf } = await api.session();
      if (action.kind === 'login') return api.signIn(csrf, action.data.username, action.data.password);
      if (action.kind === 'classroom') return request<Session>('/api/customer/classroom-session/', 'POST', csrf);
      if (action.kind === 'register') return request<Session>('/api/customer/register/', 'POST', csrf, action.data);
      return api.signOut(csrf, action.owner);
    },
    onSuccess: session => commitSession(client, session),
  });
}

export function useAccountAction(path: string, owner?: number) {
  return useMutation({
    gcTime: 0,
    mutationFn: async (data: Record<string, string>) => {
      const { csrf_token: csrf } = await api.session();
      return request<{ detail?: string }>(`/api/customer/${path}/`, 'POST', csrf, data, undefined, owner);
    },
  });
}
