import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { request, RequestError, type Session } from '../simulator/api';
import { sessionKey } from './session';

const base = '/api/customer/';
export type Profile = {
  preferred_name: string | null; preferred_location: string; primary_goal_code: string | null;
  base_currency: string; timezone: string; username: string; email: string;
  onboarding_state: 'not_started' | 'in_progress' | 'complete'; onboarding_step: number;
  default_horizon_months: number;
};
export type Entry = { id?: number; account?: number } & Record<string, string | number | boolean | null | undefined>;
export type Page = { count: number; results: Entry[]; previous: string | null; next: string | null };
export type Dashboard = {
  as_of: string; currency: string; unvalued_accounts: number; goals: Entry[];
  monthly_income: string | null; monthly_expenses: string | null; monthly_cash_flow: string | null;
  assets: string | null; liabilities: string | null; net_worth: string | null; liquid_savings: string | null;
  investments: string | null; emergency_months: string | null;
};

export function useCustomerQuery<T>(session: Session | null, resource: string, page?: number, enabled = true, accountId?: number) {
  const client = useQueryClient();
  return useQuery({
    queryKey: ['customer', session?.user?.id, resource, page, accountId],
    enabled: enabled && !!session?.user,
    queryFn: async ({ signal }) => {
      try {
        const params = new URLSearchParams();
        if (page) params.set('page', String(page));
        if (accountId) params.set('account', String(accountId));
        return await request<T>(base + resource + '/' + (params.size ? '?' + params : ''), 'GET', undefined, undefined, signal, session?.user?.id);
      } catch (error) {
        if (error instanceof RequestError && [401, 403].includes(error.status)) {
          void client.invalidateQueries({ queryKey: sessionKey });
        }
        throw error;
      }
    },
  });
}

export function useCustomerMutation(session: Session) {
  const client = useQueryClient();
  return useMutation({
    gcTime: 0,
    mutationFn: ({ path, method, data }: { path: string; method: string; data?: unknown }) =>
      request<unknown>(base + path + '/', method, session.csrf_token, data, undefined, session.user?.id),
    onSuccess: () => client.invalidateQueries({ queryKey: ['customer', session.user?.id] }),
    onError: error => {
      if (error instanceof RequestError && [401, 403].includes(error.status)) {
        void client.invalidateQueries({ queryKey: sessionKey });
      }
    },
  });
}

// Use Intl's decimal string input to avoid converting balances to binary floating point.
export function formatAmount(value: string | number | boolean | null | undefined, currency = 'USD') {
  if (value == null || value === '' || typeof value === 'boolean') return 'Not recorded';
  return new Intl.NumberFormat('en-US', { style: 'currency', currency }).format(value as number);
}
