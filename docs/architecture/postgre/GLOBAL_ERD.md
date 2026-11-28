# Global PostgreSQL architecture

One PostgreSQL 16 database, Django modular monolith, public schema. This high-level 24 table view shows major cross-domain FKs; the 69 table registry and 49 feature/scenario diagrams provide full context. No implementation or DB access is claimed. Existing 13 Market-data tables remain; private/ref/spatialextensions are proposals.

```mermaid
erDiagram
    auth_user {
        integer id PK
    }
    customer_financial_account {
        bigint id PK
    }
    customer_profile {
        integer owner_user_id PK, FK
    }
    customer_property {
        bigint id PK
    }
    customer_property_reference {
        bigint id PK
    }
    market_data_dataartifact {
        bigint id PK
    }
    market_data_datasetpublication {
        bigint dataset_id PK, FK
    }
    market_data_datasetrelease {
        bigint id PK
    }
    market_data_datasource {
        bigint id PK
    }
    market_data_geography {
        bigint id PK
    }
    market_data_instrument {
        bigint id PK
        string identity_kind
        boolean source_tradable
        string usage_restriction
    }
    market_data_instrument_series {
        bigint series_id PK, FK
    }
    market_data_marketdataset {
        bigint id PK
    }
    market_data_marketmetric {
        bigint id PK
    }
    market_data_marketobservation {
        bigint id PK
    }
    market_data_marketseries {
        bigint id PK
    }
    market_data_releaseartifact {
        bigint id PK
    }
    market_data_spatial_feature {
        bigint id PK
    }
    market_data_spatial_layer {
        bigint id PK
    }
    simulation_market_input {
        bigint id PK
    }
    simulation_result {
        bigint id PK
    }
    simulation_revision {
        bigint id PK
    }
    simulation_run {
        bigint id PK
    }
    simulation_scenario {
        bigint id PK
    }
    auth_user ||..o{ customer_financial_account : owner_user_id
    auth_user ||--o| customer_profile : owner_user_id
    market_data_geography o|..o{ customer_profile : location_geography_id
    auth_user ||..o{ customer_property : owner_user_id
    auth_user ||..o{ customer_property_reference : owner_user_id
    customer_property ||..o{ customer_property_reference : property_id
    market_data_spatial_feature ||..o{ customer_property_reference : feature_id
    market_data_marketdataset ||--o| market_data_datasetpublication : dataset_id
    market_data_datasetrelease ||..o| market_data_datasetpublication : active_release_id
    market_data_marketdataset ||..o{ market_data_datasetrelease : dataset_id
    market_data_marketdataset o|..o{ market_data_instrument : source_dataset_id
    market_data_marketseries ||--o| market_data_instrument_series : series_id
    market_data_instrument ||..o{ market_data_instrument_series : instrument_id
    market_data_datasource ||..o{ market_data_marketdataset : source_id
    market_data_datasetrelease ||..o{ market_data_marketobservation : release_id
    market_data_marketseries ||..o{ market_data_marketobservation : series_id
    market_data_marketdataset ||..o{ market_data_marketseries : dataset_id
    market_data_marketmetric ||..o{ market_data_marketseries : metric_id
    market_data_geography ||..o{ market_data_marketseries : geography_id
    market_data_datasetrelease ||..o{ market_data_releaseartifact : release_id
    market_data_dataartifact ||..o{ market_data_releaseartifact : artifact_id
    market_data_spatial_layer ||..o{ market_data_spatial_feature : layer_id
    market_data_datasetrelease ||..o{ market_data_spatial_layer : release_id
    market_data_dataartifact ||..o{ market_data_spatial_layer : artifact_id
    auth_user ||..o{ simulation_market_input : owner_user_id
    simulation_revision ||..o{ simulation_market_input : revision_id
    market_data_datasetrelease ||..o{ simulation_market_input : release_id
    market_data_marketseries ||..o{ simulation_market_input : series_id
    auth_user ||..o{ simulation_result : owner_user_id
    simulation_run ||..o{ simulation_result : run_id
    auth_user ||..o{ simulation_revision : owner_user_id
    simulation_scenario ||..o{ simulation_revision : scenario_id
    auth_user ||..o{ simulation_run : owner_user_id
    simulation_revision ||..o{ simulation_run : revision_id
    auth_user ||..o{ simulation_scenario : owner_user_id
```

Existing numerical series+observations hold source measurements. Private account/property tables hold user facts/quotes. Immutable private simulation revisions pin exact public source releases and coverage policies, then runs/results hold derived outcomes separately. Spatial features preserve source snapshot identity; private properties refer to them only through reviewed/candidate bridges. Public data artifacts never contain user documents.

No false FK isdrawn from a snapshot JSON to every copied source fact, from a session payload to auth_user, from geographic labels to parcels, or from tax candidate keys to tax polygons. Those distinctions and canonical constraints appear in TABLE_REGISTRY.md and DESIGN_DECISIONS.md.
