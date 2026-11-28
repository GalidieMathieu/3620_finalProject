# 01 - Accounts, authentication and authorization

Status: **EXISTING_FRAMEWORK_EXPECTED**. Design only; no models/tables/imports were created. One database, shared canonical public-schema names. All exact table/column/type/default/constraint definitions are in [TABLE_REGISTRY.md](TABLE_REGISTRY.md).

## A. Feature purpose

Django authentication/session/admin mechanisms retain their tables. Group/model permissions control coarse actions; every private record still requires owner-bound authorization. Framework migrations/session expiry write framework rows, never customer-facing arbitrary permission/migration writes. No custom auth implementation or password-reset-token table is introduced.

Evidence of need: PDFpp 1,11-12; actual backend/config/settings.py Django contrib apps..

## B. Mermaid ERD

Only canonical physical tables and real FKs are drawn. Dashed relationships are non-identifying FKs; solid relationships use an FK as child PK. Left 0..1 means nullable parent reference; parent-to-child cardinality is 0..many unless this FK is unique/PK or constrained by the same-dataset publication invariant. Snapshot JSON copies are intentional reproducibility payloads, not invented relational FKs.

```mermaid
erDiagram
    auth_group {
        integer id PK
        string name UK
    }
    auth_group_permissions {
        bigint id PK
        integer group_id FK
        integer permission_id FK
    }
    auth_permission {
        integer id PK
        integer content_type_id FK
        string name
        string codename
    }
    auth_user {
        integer id PK
        string username UK
        boolean is_staff
        boolean is_active
    }
    auth_user_groups {
        bigint id PK
        integer user_id FK
        integer group_id FK
    }
    auth_user_user_permissions {
        bigint id PK
        integer user_id FK
        integer permission_id FK
    }
    django_admin_log {
        integer id PK
        integer content_type_id FK
        integer user_id FK
        datetime action_time
        string object_id
        string object_repr
    }
    django_content_type {
        integer id PK
        string app_label
        string model
    }
    django_migrations {
        bigint id PK
        string app
        string name
        datetime applied
    }
    django_session {
        string session_key PK
        string session_data
        datetime expire_date
    }
    auth_group ||..o{ auth_group_permissions : group_id
    auth_permission ||..o{ auth_group_permissions : permission_id
    django_content_type ||..o{ auth_permission : content_type_id
    auth_user ||..o{ auth_user_groups : user_id
    auth_group ||..o{ auth_user_groups : group_id
    auth_user ||..o{ auth_user_user_permissions : user_id
    auth_permission ||..o{ auth_user_user_permissions : permission_id
    django_content_type o|..o{ django_admin_log : content_type_id
    auth_user ||..o{ django_admin_log : user_id
```

## C. Table descriptions

| Canonical table | Responsibility / canonical owner | Status | Use in this view |
| --- | --- | --- | --- |
| [`auth_group`](TABLE_REGISTRY.md#auth-group) | Reusable Django role groups; do not duplicate in customer. Owner:django_framework | FRAMEWORK_EXPECTED | W-owninglifecycle |
| [`auth_group_permissions`](TABLE_REGISTRY.md#auth-group-permissions) | Framework many-to-many authorization membership. Owner:django_framework | FRAMEWORK_EXPECTED | W-owninglifecycle |
| [`auth_permission`](TABLE_REGISTRY.md#auth-permission) | Framework model permission definitions. Owner:django_framework | FRAMEWORK_EXPECTED | W-owninglifecycle |
| [`auth_user`](TABLE_REGISTRY.md#auth-user) | Existing login identity and credential hash; retain configured default auth.User. Owner:django_framework | FRAMEWORK_EXPECTED | W-owninglifecycle |
| [`auth_user_groups`](TABLE_REGISTRY.md#auth-user-groups) | Framework many-to-many authorization membership. Owner:django_framework | FRAMEWORK_EXPECTED | W-owninglifecycle |
| [`auth_user_user_permissions`](TABLE_REGISTRY.md#auth-user-user-permissions) | Framework many-to-many authorization membership. Owner:django_framework | FRAMEWORK_EXPECTED | W-owninglifecycle |
| [`django_admin_log`](TABLE_REGISTRY.md#django-admin-log) | Framework administrative history; never copy financial values into logs. Owner:django_framework | FRAMEWORK_EXPECTED | W-owninglifecycle |
| [`django_content_type`](TABLE_REGISTRY.md#django-content-type) | Framework app/model identity for permissions/admin. Owner:django_framework | FRAMEWORK_EXPECTED | W-owninglifecycle |
| [`django_migrations`](TABLE_REGISTRY.md#django-migrations) | Framework applied migration history, not an acquisition log. Owner:django_framework | FRAMEWORK_EXPECTED | W-owninglifecycle |
| [`django_session`](TABLE_REGISTRY.md#django-session) | Server-side signed session payload; user identity embedded, not a relational FK. Owner:django_framework | FRAMEWORK_EXPECTED | W-owninglifecycle |

## D. Relationships

- `auth_group_permissions`: `group_id -> auth_group.id` (required 1 parent; parent has 0..manychildren); `permission_id -> auth_permission.id` (required 1 parent; parent has 0..manychildren).
- `auth_permission`: `content_type_id -> django_content_type.id` (required 1 parent; parent has 0..manychildren).
- `auth_user_groups`: `user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren); `group_id -> auth_group.id` (required 1 parent; parent has 0..manychildren).
- `auth_user_user_permissions`: `user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren); `permission_id -> auth_permission.id` (required 1 parent; parent has 0..manychildren).
- `django_admin_log`: `content_type_id -> django_content_type.id` (nullable 0..1 parent; parent has 0..manychildren); `user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren).

Every reference to a private parent additionally enforces equalowner_user_id with a composite FK; private parent IDs cannot be substituted across users. Source namespace/vintage matches require documented rules, not similar labels. A user-selected property is distinct from source parcels/addresses; candidate bridges remain reviewable evidence.

## E. Application usage

Django authentication/session/admin mechanisms retain their tables. Group/model permissions control coarse actions; every private record still requires owner-bound authorization. Framework migrations/session expiry write framework rows, never customer-facing arbitrary permission/migration writes. No custom auth implementation or password-reset-token table is introduced.

No Django service/API is implemented here. Public release/series IDs are pinned when used; future services cannot fetch providers or read CSVs in calculation requests. Permissions and private owner enforcement apply to reads,writes,exports anddeletes.

## F. Data sources and column mapping

- `backend/config/settings.py`.
- `backend/requirements.txt`.
- `backend/apps/market_data/migrations/0001_initial.py (auth dependency only)`.

See [DATASET_TO_TABLE_MAPPING.md](DATASET_TO_TABLE_MAPPING.md) for each physical product path, native units, naturalkey, transform/dedup/provenance and current import eligibility. Public datasets do not populate private income/quotes/terms/permissions; those require actual user facts. Locally saved URLs are not live-source verification.

## G. Constraints and validation

- Canonical PK/FK types, UKs, CHECKs, indexes and default/null semantics apply unchanged; see each linked table. Graph includes all FK parents; no synthetic many-to-many edge hides an unregistered junctiontable.
- One owner per private row, no cross-owner links; service owns timestamps and scope validation. User financial values never appear in public artifact metadata/logs.
- Numerical observations finite/nonmissing; absent periods are absence, never 0. Result unavailable cells have NULL with state. Units/percents/currency/index bases/return definitions and bedroom exact/range/open-ended semantics remain explicit.
- Snapshot sealing freezes input values, market release/series/time selection, coverage policy and rule evidence; published source history is never overwritten. Source ASOF is not assessment year and display is not property eligibility.
- Approved complete-release staging/finalization/publication order, versioned import limits and privateerasure order are specified in [IMPORT_DEPENDENCIES.md](IMPORT_DEPENDENCIES.md); no import executed.
- Source-specific known limits: missingOct 2025 CPI, ACS pooledsurvey/MOE/sentinels, Morgan Redfin 100.12 percent flag,34 quarantined negative metro cells, missing rental type/bedroom joints, invalid/spatial candidate/source vintage issues. No patch to source bytes or existing active releases.

## H. Open questions and deferred decisions

Email-only login, registration verification and deployment authentication policy are not specified. Retain default auth.User; no user-model swap proposed.

Future migrations must implement the proposed cross-row/owner/release guards, payload-aware spatial/relation finalization and any approved new source policies before importing that data. Current PostGIS support and Mermaidrender validation limits are reported in [VALIDATION_REPORT.md](VALIDATION_REPORT.md). Generaltradeoffs and exact proposed existing-core changes are in [DESIGN_DECISIONS.md](DESIGN_DECISIONS.md).
