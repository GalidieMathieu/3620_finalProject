# Design tokens

[tokens.css](../../../../frontend/src/styles/tokens.css) is authoritative; changes
require visual and contrast review. Old short variables are aliases, not a second theme.

| Family | Tokens / rule |
| --- | --- |
| Brand | primary #173F53; text #19374B; accent #4D8E83; accent-surface #EFF5F4; page #F6F8FA |
| Surface | surface, surface-subtle, tooltip; white cards on page background |
| Text and borders | text, text-muted, border; use adequate contrast for the actual background |
| Actions | action and action-hover use darker teal for readable white button text; brand accent alone is not a small-text background |
| Status | success-text/surface, danger/surface/border, warning-text/surface; pair with words/icons |
| Navigation | nav-hover/border/muted/accent; preserve sidebar focus and selected states |
| Charts | chart-1 through chart-10; labels and data alternatives required; no guaranteed distinction by color alone |
| Typography | font-heading Manrope Variable; font-body DM Sans Variable; 16px base, 1.5 body line height |
| Space | space-1/2/3/4/6/8: quarter-rem increments; prefer semantic shared spacing |
| Shape | radius-control 0.5rem; radius-card 1rem; shadow-card |
| Size/layout | control-height 2.625rem; sidebar-width 222px; content-width 1500px |
| Focus/motion | color-focus outline, motion-fast 120ms for justified transitions; reduced motion disables animation/transition |

CSS uses var(--token); canvas uses themeValue from styles/theme.ts because canvas
does not evaluate CSS variable strings. chartPalette provides DOM style references.
Existing responsive breakpoints (1140/900/670/350px), pixel chart geometry and compact
feature spacing are retained deliberately; they are not new color/theme exceptions.
Normalize those dimensions when changing the relevant layout, not by global search
and replace. All new shared layouts should use spacing/radius/size tokens.

Literal hex and color functions are restricted to tokens.css by check:design.
Transparent/currentColor and semantic variable references are allowed. Third-party
exceptions require an exact path and documented reason; there are none currently.
