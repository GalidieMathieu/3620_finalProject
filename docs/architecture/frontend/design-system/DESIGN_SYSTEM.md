# Northstar design system

Canonical implementation: [tokens.css](../../../../frontend/src/styles/tokens.css).
The app uses React 18 and plain CSS variables. Tailwind, Radix/shadcn, Lucide and
Recharts are not currently installed; do not create parallel infrastructure to
match a generated prototype's dependency list.

Use professional financial dashboard composition: light background, white rounded
cards, navy feature/sidebar panels, teal accents, subtle borders, controlled shadows,
Manrope headings and DM Sans body text. Fonts are bundled locally from Fontsource
variable packages; no third-party font request is needed at runtime.

Every UI task: search existing components/variants → reuse → extend by composition
or a meaningful variant → create only a genuinely new shared pattern → reconcile
applicable consumers. No arbitrary gradients, neon, glass effects, competing theme,
unnecessary animation or global redesign.

Current extracted components are FinancialFields and Feedback. Feature-specific
shell, editor, charts and result panels remain in their owning modules. The
[catalog](COMPONENT_CATALOG.md) distinguishes available components from future targets.
Django calculates results; presentation only formats them. Label assumptions,
synthetic examples and unavailable references; never use missing-data zero defaults.

Run the development server and visit /__components for the gallery. Its dynamic
import is guarded by import.meta.env.DEV and removed from production output.
Storybook was evaluated and deferred: this small inventory already shares its
components with a lightweight gallery, without another build system.

Use [tokens](DESIGN_TOKENS.md), [Builder import](BUILDER_IMPORT_GUIDE.md) and
[review checklist](UI_REVIEW_CHECKLIST.md) for the relevant task.
