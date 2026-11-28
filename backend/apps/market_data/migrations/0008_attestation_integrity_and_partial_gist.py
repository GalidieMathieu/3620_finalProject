"""Enforce exact source/prepared attestations and a real partial spatial index."""
from django.db import migrations

SQL = r"""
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


DROP INDEX ns_analysis_geom_gist;
CREATE INDEX ns_analysis_geom_gist ON market_data_spatial_feature USING gist(analysis_geom) WHERE analysis_geom IS NOT NULL;

"""
REVERSE_SQL = r"""
CREATE OR REPLACE FUNCTION ns_md_release_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE payload text; required_role text; descriptor jsonb; selection record;
        actual bigint; query text;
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
      IF descriptor IS NULL OR descriptor->>'release_id'<>NEW.id::text
         OR descriptor->>'release_fingerprint'<>NEW.release_fingerprint
         OR descriptor->>'payload_kind'<>payload OR descriptor->>'eligible_for_finalization'<>'true'
         OR NEW.validation_summary->>'selection_verified'<>'true' THEN
        RAISE EXCEPTION 'Missing verified release-specific table attestation' USING ERRCODE='23514';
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
DROP INDEX ns_analysis_geom_gist;
CREATE INDEX ns_analysis_geom_gist ON market_data_spatial_feature USING gist(analysis_geom);

"""

class Migration(migrations.Migration):
    dependencies = [('market_data', '0007_foundation_guards')]
    operations = [migrations.RunSQL(SQL, REVERSE_SQL)]
