export const exampleChoices = [
  ['housing', 'Rent vs. buy'],
  ['savings', 'Save vs. invest'],
  ['goals', 'Pay debt vs. save'],
] as const;
export type ExampleKind = typeof exampleChoices[number][0];

export function exampleKind(search: string) {
  const value = new URLSearchParams(search).get('example');
  return exampleChoices.find(([kind]) => kind === value)?.[0];
}
