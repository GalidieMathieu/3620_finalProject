# UI review checklist

Review actual changed files and consumers. Report meaningful issues with file/line,
evidence and impact; avoid subjective global redesign requests.

- Search/reuse decision and documented props/variants; no duplicate theme or API client.
- Token colors, Manrope headings, DM Sans body, consistent spacing and white/navy surfaces.
- Financial currency/units/rate basis; no missing-as-zero, fake live data or guaranteed returns.
- Keyboard order, visible focus, native semantics, labels, errors and dialog return focus.
- WCAG 2.2 AA-relevant contrast, zoom/reflow, reduced motion and non-color status cues.
- Chart legend and data alternative; labels remain readable, source/assumptions visible.
- Loading, empty, unavailable, validation and server-error states.
- Existing responsive breakpoints; 1440x900, 390x844 and 320px smoke views.
- No sensitive financial screenshots in shared artifacts.

Run npm run check and npm run test:browser from frontend. Browser checks include axe
and horizontal overflow; they do not certify all accessibility criteria or screen
reader behavior. For a visual change capture the same labeled synthetic state before
and after in the same browser/OS, wait for fonts, compare hierarchy/clipping/focus and
attach artifacts. Playwright output screenshots are not approved golden baselines.
Introduce pixel baselines only after review, pin the browser/environment and review
every update; never auto-accept a baseline to make CI pass.
