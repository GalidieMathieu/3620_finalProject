"""PostgreSQL guards for bulk writes, immutable snapshots and atomic history.

Publication callers must lock MarketDataset, then write pointer + event in the
same transaction. Deferred checks permit either write order, but reject a commit
with a missing event/pointer. No publication/import service is implemented here.
"""
from django.db import migrations


SQL = r"""
CREATE FUNCTION ns_md_identity_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE field_name text;
BEGIN
  FOREACH field_name IN ARRAY TG_ARGV LOOP
    IF (to_jsonb(NEW)->field_name) IS DISTINCT FROM (to_jsonb(OLD)->field_name) THEN
      RAISE EXCEPTION 'Market-data identity field % is immutable', field_name USING ERRCODE = '23514';
    END IF;
  END LOOP;
  RETURN NEW;
END $$;

CREATE TRIGGER md_source_identity BEFORE UPDATE ON market_data_datasource
FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('id', 'code');
CREATE TRIGGER md_dataset_identity BEFORE UPDATE ON market_data_marketdataset
FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('id', 'source_id', 'code');
CREATE TRIGGER md_geography_identity BEFORE UPDATE ON market_data_geography
FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('id', 'namespace', 'external_code', 'boundary_version', 'level');
CREATE TRIGGER md_metric_identity BEFORE UPDATE ON market_data_marketmetric
FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('id', 'code', 'unit', 'measurement_type');
CREATE TRIGGER md_series_identity BEFORE UPDATE ON market_data_marketseries
FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('id', 'dataset_id', 'metric_id', 'geography_id',
  'source_series_key', 'frequency', 'segment_code', 'seasonal_adjustment', 'methodology_code');
CREATE TRIGGER md_release_identity BEFORE UPDATE ON market_data_datasetrelease
FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('id', 'dataset_id', 'release_fingerprint',
  'contract_version', 'preparation_version', 'source_version_label', 'source_published_at', 'first_seen_at', 'created_at');
CREATE TRIGGER md_run_identity BEFORE UPDATE ON market_data_importrun
FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('id', 'dataset_id');
CREATE TRIGGER md_publication_identity BEFORE UPDATE ON market_data_datasetpublication
FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('dataset_id');

CREATE FUNCTION ns_md_immutable_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION '% records are immutable; retain provenance/history', TG_TABLE_NAME USING ERRCODE = '23514';
END $$;
CREATE TRIGGER md_artifact_immutable BEFORE UPDATE OR DELETE ON market_data_dataartifact
FOR EACH ROW EXECUTE FUNCTION ns_md_immutable_guard();
CREATE TRIGGER md_event_append_only BEFORE UPDATE OR DELETE ON market_data_publicationevent
FOR EACH ROW EXECUTE FUNCTION ns_md_immutable_guard();

CREATE FUNCTION ns_md_release_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF TG_OP = 'DELETE' THEN
    RAISE EXCEPTION 'Dataset releases are retained for provenance' USING ERRCODE = '23514';
  END IF;
  IF TG_OP = 'UPDATE' AND OLD.validation_state <> 'pending' THEN
    RAISE EXCEPTION 'Finalized releases are immutable' USING ERRCODE = '23514';
  END IF;
  IF NEW.validation_state = 'validated' AND (
    NOT EXISTS (SELECT 1 FROM market_data_releaseartifact a JOIN market_data_dataartifact b ON b.id = a.artifact_id
                WHERE a.release_id = NEW.id AND a.role = 'manifest' AND b.kind = 'manifest') OR
    NOT EXISTS (SELECT 1 FROM market_data_releaseartifact a JOIN market_data_dataartifact b ON b.id = a.artifact_id
                WHERE a.release_id = NEW.id AND a.role = 'prepared_observations' AND b.kind = 'prepared')
  ) THEN
    RAISE EXCEPTION 'Validated releases require manifest and prepared artifacts' USING ERRCODE = '23514';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER md_release_state BEFORE INSERT OR UPDATE OR DELETE ON market_data_datasetrelease
FOR EACH ROW EXECUTE FUNCTION ns_md_release_guard();

CREATE FUNCTION ns_md_staging_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE old_release bigint; new_release bigint; expected_kind text;
BEGIN
  IF TG_OP <> 'INSERT' THEN old_release := OLD.release_id; END IF;
  IF TG_OP <> 'DELETE' THEN new_release := NEW.release_id; END IF;
  IF TG_OP <> 'DELETE' AND NOT EXISTS (SELECT 1 FROM market_data_datasetrelease WHERE id = new_release) THEN
    RAISE EXCEPTION 'Snapshot parent release must exist' USING ERRCODE = '23503';
  END IF;
  -- Serialize staging writes against validation. Lock both parents in a stable
  -- order if a pending row is moved; bulk writes cannot race finalization.
  PERFORM id FROM market_data_datasetrelease WHERE id IN (old_release, new_release) ORDER BY id FOR UPDATE;
  IF EXISTS (SELECT 1 FROM market_data_datasetrelease
             WHERE id IN (old_release, new_release) AND validation_state <> 'pending') THEN
    RAISE EXCEPTION 'Only pending releases permit snapshot changes' USING ERRCODE = '23514';
  END IF;
  IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
  IF TG_TABLE_NAME = 'market_data_marketobservation' THEN
    IF NOT EXISTS (SELECT 1 FROM market_data_marketseries WHERE id = NEW.series_id) THEN
      RAISE EXCEPTION 'Observation series must exist' USING ERRCODE = '23503';
    END IF;
    IF EXISTS (SELECT 1 FROM market_data_datasetrelease r, market_data_marketseries s
               WHERE r.id = NEW.release_id AND s.id = NEW.series_id AND r.dataset_id <> s.dataset_id) THEN
      RAISE EXCEPTION 'Observation series and release must share a dataset' USING ERRCODE = '23514';
    END IF;
  ELSE
    IF NOT EXISTS (SELECT 1 FROM market_data_dataartifact WHERE id = NEW.artifact_id) THEN
      RAISE EXCEPTION 'Release artifact must exist' USING ERRCODE = '23503';
    END IF;
    expected_kind := CASE NEW.role WHEN 'manifest' THEN 'manifest' WHEN 'prepared_observations' THEN 'prepared' ELSE NULL END;
    IF expected_kind IS NOT NULL AND EXISTS (
      SELECT 1 FROM market_data_dataartifact WHERE id = NEW.artifact_id AND kind <> expected_kind
    ) THEN
      RAISE EXCEPTION 'Release artifact kind does not match required role' USING ERRCODE = '23514';
    END IF;
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER md_observation_staging BEFORE INSERT OR UPDATE OR DELETE ON market_data_marketobservation
FOR EACH ROW EXECUTE FUNCTION ns_md_staging_guard();
CREATE TRIGGER md_artifact_staging BEFORE INSERT OR UPDATE OR DELETE ON market_data_releaseartifact
FOR EACH ROW EXECUTE FUNCTION ns_md_staging_guard();

CREATE FUNCTION ns_md_audit_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF TG_TABLE_NAME = 'market_data_importrun' THEN
    IF NEW.release_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM market_data_datasetrelease WHERE id = NEW.release_id) THEN
      RAISE EXCEPTION 'Import release must exist' USING ERRCODE = '23503';
    END IF;
    IF EXISTS (SELECT 1 FROM market_data_datasetrelease WHERE id = NEW.release_id AND dataset_id <> NEW.dataset_id) THEN
      RAISE EXCEPTION 'Import run and release must share a dataset' USING ERRCODE = '23514';
    END IF;
    IF EXISTS (SELECT 1 FROM market_data_publicationevent WHERE run_id = NEW.id
               AND NEW.release_id IS NOT NULL AND new_release_id <> NEW.release_id) THEN
      RAISE EXCEPTION 'Import run cannot be retargeted after publication' USING ERRCODE = '23514';
    END IF;
  ELSE
    IF NOT EXISTS (SELECT 1 FROM market_data_importrun WHERE id = NEW.run_id)
       OR (NEW.series_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM market_data_marketseries WHERE id = NEW.series_id)) THEN
      RAISE EXCEPTION 'Validation issue parents must exist' USING ERRCODE = '23503';
    END IF;
    IF EXISTS (SELECT 1 FROM market_data_importrun r, market_data_marketseries s
               WHERE r.id = NEW.run_id AND s.id = NEW.series_id AND r.dataset_id <> s.dataset_id) THEN
      RAISE EXCEPTION 'Validation issue and series must share a dataset' USING ERRCODE = '23514';
    END IF;
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER md_run_dataset BEFORE INSERT OR UPDATE ON market_data_importrun
FOR EACH ROW EXECUTE FUNCTION ns_md_audit_guard();
CREATE TRIGGER md_issue_dataset BEFORE INSERT OR UPDATE ON market_data_validationissue
FOR EACH ROW EXECUTE FUNCTION ns_md_audit_guard();

CREATE FUNCTION ns_md_publication_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE candidate_dataset bigint; candidate_state text;
BEGIN
  -- Lock the parent that exists even for a concurrent first publication.
  PERFORM id FROM market_data_marketdataset WHERE id = NEW.dataset_id FOR UPDATE;
  SELECT dataset_id, validation_state INTO candidate_dataset, candidate_state
    FROM market_data_datasetrelease WHERE id = NEW.active_release_id FOR SHARE;
  IF candidate_dataset IS DISTINCT FROM NEW.dataset_id OR candidate_state IS DISTINCT FROM 'validated' THEN
    RAISE EXCEPTION 'Publication requires a validated release from this dataset' USING ERRCODE = '23514';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER md_publication_candidate BEFORE INSERT OR UPDATE ON market_data_datasetpublication
FOR EACH ROW EXECUTE FUNCTION ns_md_publication_guard();

CREATE FUNCTION ns_md_event_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE last_event market_data_publicationevent%ROWTYPE; candidate_dataset bigint; candidate_state text;
BEGIN
  PERFORM id FROM market_data_marketdataset WHERE id = NEW.dataset_id FOR UPDATE;
  SELECT dataset_id, validation_state INTO candidate_dataset, candidate_state
    FROM market_data_datasetrelease WHERE id = NEW.new_release_id FOR SHARE;
  PERFORM id FROM market_data_importrun WHERE id = NEW.run_id FOR SHARE;
  IF candidate_dataset IS DISTINCT FROM NEW.dataset_id OR candidate_state IS DISTINCT FROM 'validated' THEN
    RAISE EXCEPTION 'Publication event requires a validated release from this dataset' USING ERRCODE = '23514';
  END IF;
  IF EXISTS (SELECT 1 FROM market_data_datasetrelease WHERE id = NEW.previous_release_id AND dataset_id <> NEW.dataset_id)
     OR EXISTS (SELECT 1 FROM market_data_importrun WHERE id = NEW.run_id AND
                (dataset_id <> NEW.dataset_id OR (release_id IS NOT NULL AND release_id <> NEW.new_release_id))) THEN
    RAISE EXCEPTION 'Publication event provenance must share dataset and release' USING ERRCODE = '23514';
  END IF;
  IF (NEW.previous_release_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM market_data_datasetrelease WHERE id = NEW.previous_release_id))
     OR (NEW.run_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM market_data_importrun WHERE id = NEW.run_id)) THEN
    RAISE EXCEPTION 'Publication event provenance must exist' USING ERRCODE = '23503';
  END IF;
  SELECT * INTO last_event FROM market_data_publicationevent WHERE dataset_id = NEW.dataset_id ORDER BY id DESC LIMIT 1;
  IF NEW.previous_release_id IS DISTINCT FROM last_event.new_release_id
     OR (last_event.id IS NOT NULL AND (NEW.id <= last_event.id OR NEW.activated_at < last_event.activated_at)) THEN
    RAISE EXCEPTION 'Publication event must extend the current history in order' USING ERRCODE = '23514';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER md_event_candidate BEFORE INSERT ON market_data_publicationevent
FOR EACH ROW EXECUTE FUNCTION ns_md_event_guard();

CREATE FUNCTION ns_md_publication_consistent() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE dataset_key bigint; last_event market_data_publicationevent%ROWTYPE;
        pointer market_data_datasetpublication%ROWTYPE;
BEGIN
  dataset_key := CASE WHEN TG_OP = 'DELETE' THEN OLD.dataset_id ELSE NEW.dataset_id END;
  PERFORM id FROM market_data_marketdataset WHERE id = dataset_key FOR UPDATE;
  SELECT * INTO last_event FROM market_data_publicationevent WHERE dataset_id = dataset_key ORDER BY id DESC LIMIT 1;
  SELECT * INTO pointer FROM market_data_datasetpublication WHERE dataset_id = dataset_key;
  IF pointer.active_release_id IS DISTINCT FROM last_event.new_release_id
     OR pointer.activated_at IS DISTINCT FROM last_event.activated_at THEN
    RAISE EXCEPTION 'Publication pointer and latest event must commit together' USING ERRCODE = '23514';
  END IF;
  RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER md_publication_history_consistent
AFTER INSERT OR UPDATE OR DELETE ON market_data_datasetpublication
DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION ns_md_publication_consistent();
CREATE CONSTRAINT TRIGGER md_event_pointer_consistent
AFTER INSERT ON market_data_publicationevent
DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION ns_md_publication_consistent();
"""

REVERSE_SQL = r"""
DROP FUNCTION ns_md_publication_consistent() CASCADE;
DROP FUNCTION ns_md_event_guard() CASCADE;
DROP FUNCTION ns_md_publication_guard() CASCADE;
DROP FUNCTION ns_md_audit_guard() CASCADE;
DROP FUNCTION ns_md_staging_guard() CASCADE;
DROP FUNCTION ns_md_release_guard() CASCADE;
DROP FUNCTION ns_md_immutable_guard() CASCADE;
DROP FUNCTION ns_md_identity_guard() CASCADE;
"""


class Migration(migrations.Migration):
    dependencies = [('market_data', '0001_initial')]
    operations = [migrations.RunSQL(SQL, REVERSE_SQL)]
