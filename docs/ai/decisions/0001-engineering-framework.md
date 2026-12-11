# ADR 0001: Repository-native Codex and UI foundation

Date: 2026-11-29. Status: accepted for the engineering-framework assignment.

Context: the live frontend is React/Vite with native controls and CSS; it is not the
larger Tailwind/Radix prototype stack. Existing Simulation work and retained data
must remain intact. CI and reusable agent workflows were absent.

Decision: use .agents/skills, standalone .codex/agents TOML and minimal project
configuration verified against current official docs. Keep models selectable. Use
shared CSS semantic tokens, extract existing fields/dialog/error components and
document them with a development-only gallery. Retain native dialog behavior rather
than install Radix only to recreate it. Use Playwright for real focus/accessibility
checks, Vitest for API-client behavior, and lightweight static/security gates.
Use real ephemeral PostGIS in CI for ORM tests; never emulate it with SQLite.

Alternatives: wholesale Tailwind/shadcn migration, dozens of unused catalog components,
Storybook and a second UI shell were disproportionate to the current inventory.
Storybook remains an option when independent components/states justify its setup.

Consequences: legacy feature markup stays local; formatter scope is incremental.
Fonts are self-hosted package assets. New abstractions require actual consumers.
Screenshot artifacts support human review; a reviewed baseline can be added later.
Reviewer prose alone is not access control; enforced read-only review uses a
read-only parent. Config validation is not proof of IDE loading.
