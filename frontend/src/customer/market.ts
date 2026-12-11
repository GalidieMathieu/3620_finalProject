import { useQuery } from '@tanstack/react-query';
import { request } from '../simulator/api';

export type MarketKind = 'home_value' | 'rent';
export type Series = {
  series_id: string; kind: MarketKind; source_name: string; definition: string; unit: string;
  release_id: string; frequency: string; segment: string; seasonal_adjustment: string;
  geography: { id: string; name: string; level: string };
  display_geography: { id: string; name: string };
};
export type HousingReference = {
  kind: MarketKind; seriesId: string; geographyId: string; area: string; source: string; date: string; value: string;
};
type MarketPage = { series: Series[]; next_after: string | null };
export const marketPath = '/api/simulation/v1/market/';

function seriesPage(kind: MarketKind, after: string, area: string, signal: AbortSignal) {
  return request<MarketPage>(marketPath + 'series/?' + new URLSearchParams({ kind, after, ...(area && { area }) }),
    'GET', undefined, undefined, signal);
}

export function useMarketSeries(kind: MarketKind, after = '0', area = '', enabled = true) {
  return useQuery({
    queryKey: ['housing-markets', kind, after, area], staleTime: 5 * 60_000, enabled,
    queryFn: async ({ signal }) => {
      let next = after;
      for (let page = 0; ; page++) {
        const result = await seriesPage(kind, next, area, signal);
        if (result.series.length || !result.next_after || page === 3) return result;
        next = result.next_after;
      }
    },
  });
}

export function useHousingCatalog(enabled: boolean) {
  const homes = useMarketSeries('home_value', '0', '', enabled);
  const rents = useMarketSeries('rent', '0', '', enabled);
  return {
    hasHousing: Boolean(homes.data?.series.length || rents.data?.series.length || homes.data?.next_after || rents.data?.next_after),
    hasRents: Boolean(rents.data?.series.length),
    hasHomes: Boolean(homes.data?.series.length),
  };
}
