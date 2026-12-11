# Frontend

Reuse the shell, src/components, src/styles/tokens.css and simulator/api.ts.
For visual changes, check the affected component and token first. Consult the
design system/catalog for new patterns or shared variants. Use native accessible
controls and test relevant keyboard, focus, contrast and responsive states.

For API changes, read the Simulation frontend integration guide. Preserve decimal
strings, same-origin sessions and CSRF. Keep demo data labeled and separate from
live responses. Django owns projection math. Use npm run check and relevant
browser tests. Builder imports use the existing shell and theme.
