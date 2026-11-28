CREATE OR REPLACE FUNCTION ns_md_release_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE payload text; required_role text; descriptor jsonb; selection record;
        actual bigint; query text; lineage_hash text;
BEGIN
  IF TG_OP='DELETE' THEN
    RAISE EXCEPTION 'Dataset releases are retained for provenance' USING ERRCODE='23514';
  END IF;
  IF TG_OP='UPDATE' AND OLD.validation_state<>'pending' THEN
    RAISE EXCEPTION 'Finalized releases are immutable' USING ERRCODE='23514';
  END IF;
  IF NEW.validation_state='validated' THEN
    SELECT payload_kind INTO payload FROM market_data_marketdataset WHERE id=NEW.dataset_id;
    required_role := CASE payload WHEN 'numerical' THEN 'prepared_observations'
                     WHEN 'spatial' THEN 'prepared_spatial' WHEN 'reference' THEN 'prepared_reference'
                     WHEN 'relations' THEN 'prepared_relations' END;
    IF required_role IS NULL OR
       NOT EXISTS(SELECT 1 FROM market_data_releaseartifact l JOIN market_data_dataartifact a ON a.id=l.artifact_id
                  WHERE l.release_id=NEW.id AND l.role='manifest' AND a.kind='manifest') OR
       NOT EXISTS(SELECT 1 FROM market_data_releaseartifact l JOIN market_data_dataartifact a ON a.id=l.artifact_id
                  WHERE l.release_id=NEW.id AND l.role=required_role AND a.kind='prepared') THEN
      RAISE EXCEPTION 'Validated releases require manifest and payload-specific prepared artifacts' USING ERRCODE='23514';
    END IF;
    IF NEW.contract_version='northstar-table-files/v1' THEN
      SELECT a.metadata INTO descriptor FROM market_data_releaseartifact l JOIN market_data_dataartifact a ON a.id=l.artifact_id
       WHERE l.release_id=NEW.id AND l.role='manifest'
         AND a.sha256=NEW.validation_summary->>'attestation_sha256'
         AND a.metadata->>'adapter_contract'='northstar-table-attestation/v1.1';
      IF descriptor IS NULL OR descriptor->>'release_id' IS DISTINCT FROM NEW.id::text
         OR descriptor->>'release_fingerprint' IS DISTINCT FROM NEW.release_fingerprint
         OR descriptor->>'payload_kind' IS DISTINCT FROM payload OR descriptor->>'eligible_for_finalization' IS DISTINCT FROM 'true'
         OR NEW.validation_summary->>'selection_verified' IS DISTINCT FROM 'true'
         OR jsonb_typeof(descriptor->'selected_tables') IS DISTINCT FROM 'object'
         OR descriptor->'selected_tables'='{}'::jsonb
         OR jsonb_typeof(descriptor->'prepared_sha256s') IS DISTINCT FROM 'array' THEN
        RAISE EXCEPTION 'Missing verified release-specific table attestation' USING ERRCODE='23514';
      END IF;
      IF EXISTS(SELECT 1 FROM jsonb_array_elements_text(descriptor->'prepared_sha256s') expected
                WHERE NOT EXISTS(SELECT 1 FROM market_data_releaseartifact l JOIN market_data_dataartifact a ON a.id=l.artifact_id
                                  WHERE l.release_id=NEW.id AND l.role=required_role AND a.kind='prepared' AND a.sha256=expected.value)) THEN
        RAISE EXCEPTION 'Prepared file association missing from attested release' USING ERRCODE='23514';
      END IF;
      SELECT encode(sha256(convert_to(string_agg(l.artifact_id::text||':'||a.sha256||':'||l.role||':'||l.position::text,
             E'\n' ORDER BY l.role,l.position),'UTF8')),'hex') INTO lineage_hash
        FROM market_data_releaseartifact l JOIN market_data_dataartifact a ON a.id=l.artifact_id
       WHERE l.release_id=NEW.id AND l.role IN('source_input','quality_report','geographic_reference');
      IF lineage_hash IS DISTINCT FROM descriptor->>'original_lineage_sha256' THEN
        RAISE EXCEPTION 'Original source associations diverge from attestation' USING ERRCODE='23514';
      END IF;
      IF payload='numerical' AND NOT (descriptor->'selected_tables' ? 'public.market_data_marketobservation') THEN
        RAISE EXCEPTION 'Evidence-only numerical release cannot finalize' USING ERRCODE='23514';
      END IF;
      FOR selection IN SELECT * FROM jsonb_each_text(descriptor->'selected_tables') LOOP
        query := CASE selection.key
          WHEN 'public.market_data_marketobservation' THEN 'SELECT count(*) FROM market_data_marketobservation WHERE release_id=$1'
          WHEN 'public.market_data_acquisition_event' THEN 'SELECT count(*) FROM market_data_acquisition_event WHERE dataset_id=$2'
          WHEN 'public.market_data_marketseries' THEN 'SELECT count(*) FROM market_data_marketseries WHERE dataset_id=$2'
          WHEN 'public.market_data_housing_segment' THEN 'SELECT count(*) FROM market_data_housing_segment h JOIN market_data_marketseries s ON s.id=h.series_id WHERE s.dataset_id=$2'
          WHEN 'public.market_data_instrument_series' THEN 'SELECT count(*) FROM market_data_instrument_series h JOIN market_data_marketseries s ON s.id=h.series_id WHERE s.dataset_id=$2'
          WHEN 'public.market_data_spatial_layer' THEN 'SELECT count(*) FROM market_data_spatial_layer WHERE release_id=$1'
          WHEN 'public.market_data_spatial_feature' THEN 'SELECT count(*) FROM market_data_spatial_feature f JOIN market_data_spatial_layer l ON l.id=f.layer_id WHERE l.release_id=$1'
          WHEN 'public.market_data_geography_feature' THEN 'SELECT count(*) FROM market_data_geography_feature g JOIN market_data_spatial_feature f ON f.id=g.feature_id JOIN market_data_spatial_layer l ON l.id=f.layer_id WHERE l.release_id=$1'
          WHEN 'public.market_data_coverage_policy' THEN 'SELECT count(*) FROM market_data_coverage_policy WHERE release_id=$1'
          WHEN 'public.market_data_coverage_rule' THEN 'SELECT count(*) FROM market_data_coverage_rule r JOIN market_data_coverage_policy p ON p.id=r.policy_id WHERE p.release_id=$1'
          WHEN 'public.market_data_address_parcel_match' THEN 'SELECT count(*) FROM market_data_address_parcel_match WHERE release_id=$1'
          WHEN 'public.market_data_address_parcel_candidate' THEN 'SELECT count(*) FROM market_data_address_parcel_candidate c JOIN market_data_address_parcel_match m ON m.id=c.match_id WHERE m.release_id=$1'
          WHEN 'public.market_data_parcel_tax_group' THEN 'SELECT count(*) FROM market_data_parcel_tax_group WHERE release_id=$1'
          WHEN 'public.market_data_parcel_tax_candidate_key' THEN 'SELECT count(*) FROM market_data_parcel_tax_candidate_key c JOIN market_data_parcel_tax_group g ON g.id=c.group_id WHERE g.release_id=$1'
          WHEN 'public.market_data_zip_county_crosswalk' THEN 'SELECT count(*) FROM market_data_zip_county_crosswalk WHERE release_id=$1'
          WHEN 'public.market_data_tax_nomenclature' THEN 'SELECT count(*) FROM market_data_tax_nomenclature WHERE release_id=$1'
          WHEN 'public.market_data_dataartifact' THEN 'SELECT count(DISTINCT artifact_id) FROM market_data_releaseartifact WHERE release_id=$1 AND role IN(''source_input'',''quality_report'',''geographic_reference'')'
          ELSE NULL END;
        IF query IS NULL THEN RAISE EXCEPTION 'Unknown attested table' USING ERRCODE='23514'; END IF;
        EXECUTE query INTO actual USING NEW.id, NEW.dataset_id;
        IF actual<>selection.value::bigint THEN
          RAISE EXCEPTION 'Attested row count mismatch for %', selection.key USING ERRCODE='23514';
        END IF;
      END LOOP;
    END IF;
  END IF;
  RETURN NEW;
END $$;

CREATE FUNCTION ns_foundation_children_insert() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE invalid boolean;
BEGIN
  -- One parent lock per touched release, instead of millions of repeated row locks.
  EXECUTE 'SELECT id FROM market_data_datasetrelease WHERE id IN ('||TG_ARGV[0]||') ORDER BY id FOR UPDATE';
  EXECUTE 'SELECT EXISTS(SELECT 1 FROM market_data_datasetrelease WHERE validation_state<>''pending'' AND id IN ('||TG_ARGV[0]||'))' INTO invalid;
  IF invalid THEN RAISE EXCEPTION 'Only pending releases accept snapshot rows' USING ERRCODE='23514'; END IF;
  IF TG_TABLE_NAME='market_data_spatial_layer' THEN
    IF EXISTS(SELECT 1 FROM new_rows n JOIN market_data_datasetrelease r ON r.id=n.release_id JOIN market_data_marketdataset d ON d.id=r.dataset_id WHERE d.payload_kind NOT IN('spatial','reference')) THEN
      RAISE EXCEPTION 'Spatial layer requires spatial/reference payload' USING ERRCODE='23514';
    END IF;
  ELSIF TG_TABLE_NAME='market_data_address_parcel_match' THEN
    IF EXISTS(SELECT 1 FROM new_rows n JOIN market_data_spatial_feature f ON f.id=n.address_feature_id JOIN market_data_spatial_layer l ON l.id=f.layer_id WHERE l.layer_kind<>'address') THEN
      RAISE EXCEPTION 'Address match requires address feature' USING ERRCODE='23514';
    END IF;
  ELSIF TG_TABLE_NAME='market_data_address_parcel_candidate' THEN
    IF EXISTS(SELECT 1 FROM new_rows n JOIN market_data_address_parcel_match m ON m.id=n.match_id
              JOIN market_data_spatial_feature a ON a.id=m.address_feature_id JOIN market_data_spatial_feature p ON p.id=n.parcel_feature_id
              JOIN market_data_spatial_layer l ON l.id=p.layer_id WHERE l.layer_kind<>'parcel_lir' OR a.county_fips IS DISTINCT FROM p.county_fips) THEN
      RAISE EXCEPTION 'Parcel candidate must have evidenced kind/county' USING ERRCODE='23514';
    END IF;
  ELSIF TG_TABLE_NAME='market_data_zip_county_crosswalk' THEN
    IF EXISTS(SELECT 1 FROM new_rows n JOIN market_data_geography z ON z.id=n.postal_zip_geography_id JOIN market_data_geography c ON c.id=n.county_geography_id
              WHERE z.level<>'zip' OR c.level<>'county' OR n.ratio_origin_code<>CASE n.direction WHEN 'zip_to_county' THEN z.external_code ELSE c.external_code END) THEN
      RAISE EXCEPTION 'Crosswalk must retain directional postal ZIP/county identities' USING ERRCODE='23514';
    END IF;
  END IF;
  RETURN NULL;
END $$;

CREATE FUNCTION ns_foundation_child_change() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE old_release bigint; new_release bigint;
BEGIN
  EXECUTE TG_ARGV[1] INTO old_release USING (to_jsonb(OLD)->>TG_ARGV[0])::bigint;
  IF TG_OP='UPDATE' THEN
    EXECUTE TG_ARGV[1] INTO new_release USING (to_jsonb(NEW)->>TG_ARGV[0])::bigint;
  END IF;
  PERFORM id FROM market_data_datasetrelease WHERE id IN(old_release,new_release) ORDER BY id FOR UPDATE;
  IF EXISTS(SELECT 1 FROM market_data_datasetrelease WHERE id IN(old_release,new_release) AND validation_state<>'pending') THEN
    RAISE EXCEPTION 'Finalized snapshot children are immutable' USING ERRCODE='23514';
  END IF;
  IF TG_OP='DELETE' THEN RETURN OLD; END IF;
  RETURN NEW;
END $$;

CREATE FUNCTION ns_foundation_private_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE revision_key bigint; revision_row simulation_revision%ROWTYPE; run_row simulation_run%ROWTYPE;
BEGIN
  IF TG_OP='DELETE' AND current_setting('northstar.owner_erasure',true)='true' THEN RETURN OLD; END IF;
  IF TG_TABLE_NAME='simulation_revision' THEN
    IF TG_OP<>'INSERT' AND OLD.sealed_at IS NOT NULL THEN
      RAISE EXCEPTION 'Sealed revisions are immutable except owner erasure' USING ERRCODE='23514';
    END IF;
    IF TG_OP<>'DELETE' AND NEW.sealed_at IS NOT NULL THEN
      IF NEW.household_snapshot='{}'::jsonb OR NEW.input_provenance='{}'::jsonb THEN
        RAISE EXCEPTION 'Cannot seal empty household/provenance snapshots' USING ERRCODE='23514';
      END IF;
    END IF;
  ELSIF TG_TABLE_NAME IN('simulation_market_input','simulation_rule_evidence') THEN
    revision_key := CASE WHEN TG_OP='DELETE' THEN OLD.revision_id ELSE NEW.revision_id END;
    SELECT * INTO revision_row FROM simulation_revision WHERE id=revision_key FOR UPDATE;
    IF revision_row.sealed_at IS NOT NULL OR (TG_OP='UPDATE' AND EXISTS(SELECT 1 FROM simulation_revision WHERE id=OLD.revision_id AND sealed_at IS NOT NULL)) THEN
      RAISE EXCEPTION 'Sealed revision associations are immutable' USING ERRCODE='23514';
    END IF;
    IF TG_TABLE_NAME='simulation_market_input' AND TG_OP<>'DELETE' THEN
      IF NOT EXISTS(SELECT 1 FROM market_data_marketseries s JOIN market_data_datasetrelease r ON r.dataset_id=s.dataset_id
                    WHERE s.id=NEW.series_id AND r.id=NEW.release_id AND r.validation_state='validated') THEN
        RAISE EXCEPTION 'Market input requires validated same-dataset series/release' USING ERRCODE='23514';
      END IF;
    END IF;
  ELSIF TG_TABLE_NAME='simulation_run' THEN
    IF TG_OP<>'INSERT' AND OLD.status IN('succeeded','partial') THEN
      RAISE EXCEPTION 'Completed runs are immutable' USING ERRCODE='23514';
    END IF;
    IF TG_OP<>'DELETE' THEN
      IF NOT EXISTS(SELECT 1 FROM simulation_revision WHERE id=NEW.revision_id AND sealed_at IS NOT NULL) THEN
        RAISE EXCEPTION 'Run requires sealed revision' USING ERRCODE='23514';
      END IF;
      IF NEW.status IN('succeeded','partial','failed') AND NEW.finished_at IS NULL THEN
        RAISE EXCEPTION 'Terminal run requires finish timestamp' USING ERRCODE='23514';
      END IF;
    END IF;
  ELSIF TG_TABLE_NAME='simulation_result' THEN
    SELECT * INTO run_row FROM simulation_run WHERE id=CASE WHEN TG_OP='DELETE' THEN OLD.run_id ELSE NEW.run_id END FOR UPDATE;
    IF run_row.status IN('succeeded','partial') THEN
      RAISE EXCEPTION 'Completed result cells are immutable' USING ERRCODE='23514';
    END IF;
    IF TG_OP<>'DELETE' AND NEW.period_index>(SELECT horizon_months FROM simulation_revision WHERE id=run_row.revision_id) THEN
      RAISE EXCEPTION 'Result period exceeds revision horizon' USING ERRCODE='23514';
    END IF;
  END IF;
  IF TG_OP='DELETE' THEN RETURN OLD; END IF;
  RETURN NEW;
END $$;
