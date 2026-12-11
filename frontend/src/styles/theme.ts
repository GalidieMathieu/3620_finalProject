/** CSS variables work in DOM styles; canvas needs their computed values. */
export const chartPalette = Array.from({ length: 10 }, (_, i) => `var(--chart-${i + 1})`);

export function themeValue(token: string): string {
  return getComputedStyle(document.documentElement).getPropertyValue(token).trim();
}
