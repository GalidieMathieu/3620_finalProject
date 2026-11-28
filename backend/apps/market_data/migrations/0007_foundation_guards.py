"""Owner, release, spatial and sealed-input guards; existing history preserved."""
from django.db import migrations

SQL = r"""
ALTER TABLE "customer_profile" ADD CONSTRAINT "nsg_7e967021d4dc209a02" CHECK (jsonb_typeof("onboarding_answers")='object' AND octet_length("onboarding_answers"::text)<=1048576);
CREATE TRIGGER nsg_owner_8c51a546d2fa BEFORE UPDATE ON customer_profile FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('owner_user_id');
CREATE TRIGGER nsg_owner_58abb728a4e6 BEFORE UPDATE ON customer_evidence_document FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('owner_user_id');
CREATE TRIGGER nsg_owner_14ad1a6dced8 BEFORE UPDATE ON customer_financial_account FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('owner_user_id');
ALTER TABLE "customer_account_balance" ADD CONSTRAINT "nsg_34e45d0c696bb868c7" FOREIGN KEY ("account_id","owner_user_id") REFERENCES "customer_financial_account" ("id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "customer_account_balance" ADD CONSTRAINT "nsg_42aea1315864ecdb8a" FOREIGN KEY ("evidence_document_id","owner_user_id") REFERENCES "customer_evidence_document" ("id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
CREATE TRIGGER nsg_owner_84fe071f2bcd BEFORE UPDATE ON customer_account_balance FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('owner_user_id');
CREATE TRIGGER nsg_owner_cf73d538025f BEFORE UPDATE ON customer_income_stream FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('owner_user_id');
CREATE TRIGGER nsg_owner_0360ee3ef3c8 BEFORE UPDATE ON customer_expense FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('owner_user_id');
ALTER TABLE "customer_liability_terms" ADD CONSTRAINT "nsg_732970ccb2270a1823" FOREIGN KEY ("account_id","owner_user_id") REFERENCES "customer_financial_account" ("id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "customer_liability_terms" ADD CONSTRAINT "nsg_bab943bb0d2dc8b73b" FOREIGN KEY ("evidence_document_id","owner_user_id") REFERENCES "customer_evidence_document" ("id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
CREATE TRIGGER nsg_owner_95127205042d BEFORE UPDATE ON customer_liability_terms FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('owner_user_id');
CREATE TRIGGER nsg_owner_fb013d04923f BEFORE UPDATE ON customer_goal FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('owner_user_id');
CREATE TRIGGER nsg_owner_d7e98d7e0310 BEFORE UPDATE ON customer_budget FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('owner_user_id');
ALTER TABLE "customer_budget_line" ADD CONSTRAINT "nsg_256c49f35871f375d0" FOREIGN KEY ("budget_id","owner_user_id") REFERENCES "customer_budget" ("id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "customer_budget_line" ADD CONSTRAINT "nsg_3e64169b99f0829fed" FOREIGN KEY ("goal_id","owner_user_id") REFERENCES "customer_goal" ("id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
CREATE TRIGGER nsg_owner_95cc72dd9779 BEFORE UPDATE ON customer_budget_line FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('owner_user_id');
ALTER TABLE "customer_goal_allocation" ADD CONSTRAINT "nsg_36d5961dc9e06d27fd" FOREIGN KEY ("goal_id","owner_user_id") REFERENCES "customer_goal" ("id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "customer_goal_allocation" ADD CONSTRAINT "nsg_392a512dc7d3d9e444" FOREIGN KEY ("account_id","owner_user_id") REFERENCES "customer_financial_account" ("id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
CREATE TRIGGER nsg_owner_416b45b31718 BEFORE UPDATE ON customer_goal_allocation FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('owner_user_id');
ALTER TABLE "customer_tax_profile" ADD CONSTRAINT "nsg_4226949db29e263a9a" CHECK (jsonb_typeof("account_and_ownership_facts")='object' AND octet_length("account_and_ownership_facts"::text)<=1048576);
CREATE TRIGGER nsg_owner_344f50574ad4 BEFORE UPDATE ON customer_tax_profile FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('owner_user_id');
ALTER TABLE "market_data_acquisition_event" ADD CONSTRAINT "nsg_a387f2a0ebd86848e9" CHECK (jsonb_typeof("receipt_metadata")='object' AND octet_length("receipt_metadata"::text)<=1048576);
ALTER TABLE "market_data_spatial_layer" ADD CONSTRAINT "nsg_af1275d226c59fb9c7" CHECK (jsonb_typeof("descriptor")='object' AND octet_length("descriptor"::text)<=1048576);
ALTER TABLE "market_data_spatial_feature" ADD CONSTRAINT "nsg_3781c449260c393461" FOREIGN KEY ("layer_id","native_srid") REFERENCES "market_data_spatial_layer" ("id","native_srid") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "market_data_spatial_feature" ADD CONSTRAINT "nsg_c8eaae8cd81482a4b8" CHECK (jsonb_typeof("native_attributes")='object' AND octet_length("native_attributes"::text)<=1048576);
ALTER TABLE "market_data_spatial_feature" ADD CONSTRAINT "nsg_0bd71bcd586e9df7ee" CHECK (jsonb_typeof("quality_details")='object' AND octet_length("quality_details"::text)<=1048576);
ALTER TABLE "market_data_geography_relation" ADD CONSTRAINT "nsg_dd6ce1675b22fa72c1" CHECK (jsonb_typeof("limitations")='object' AND octet_length("limitations"::text)<=1048576);
ALTER TABLE "market_data_coverage_rule" ADD CONSTRAINT "nsg_f0d1ab51b1f76ebb02" CHECK (jsonb_typeof("source_flags")='object' AND octet_length("source_flags"::text)<=1048576);
ALTER TABLE "market_data_instrument" ADD CONSTRAINT "nsg_f8a73d86cee27d7210" CHECK (jsonb_typeof("definition")='object' AND octet_length("definition"::text)<=1048576);
ALTER TABLE "customer_position" ADD CONSTRAINT "nsg_608beab975732ad189" FOREIGN KEY ("account_id","owner_user_id") REFERENCES "customer_financial_account" ("id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "customer_position" ADD CONSTRAINT "nsg_25224d3012a2692a7a" FOREIGN KEY ("evidence_document_id","owner_user_id") REFERENCES "customer_evidence_document" ("id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
CREATE TRIGGER nsg_owner_682ee9b339ea BEFORE UPDATE ON customer_position FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('owner_user_id');
ALTER TABLE "customer_product_quote" ADD CONSTRAINT "nsg_b713c18ce0a355a509" FOREIGN KEY ("evidence_document_id","owner_user_id") REFERENCES "customer_evidence_document" ("id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "customer_product_quote" ADD CONSTRAINT "nsg_ad8ca543dd64047a5c" CHECK (jsonb_typeof("fees_and_liquidity")='object' AND octet_length("fees_and_liquidity"::text)<=1048576);
ALTER TABLE "customer_product_quote" ADD CONSTRAINT "nsg_9afc63d4f3b2fb3af1" CHECK (jsonb_typeof("contract_terms")='object' AND octet_length("contract_terms"::text)<=1048576);
CREATE TRIGGER nsg_owner_54e8e578bfe6 BEFORE UPDATE ON customer_product_quote FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('owner_user_id');
CREATE TRIGGER nsg_owner_82aeb2fa9bb1 BEFORE UPDATE ON customer_property FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('owner_user_id');
ALTER TABLE "customer_property_unit" ADD CONSTRAINT "nsg_aeddf73a391d1aa0de" FOREIGN KEY ("property_id","owner_user_id") REFERENCES "customer_property" ("id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
CREATE TRIGGER nsg_owner_3a03c021373c BEFORE UPDATE ON customer_property_unit FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('owner_user_id');
ALTER TABLE "customer_property_reference" ADD CONSTRAINT "nsg_5d03925ce7256972c1" FOREIGN KEY ("property_id","owner_user_id") REFERENCES "customer_property" ("id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "customer_property_reference" ADD CONSTRAINT "nsg_b3e85fe6e5d4167971" FOREIGN KEY ("evidence_document_id","owner_user_id") REFERENCES "customer_evidence_document" ("id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
CREATE TRIGGER nsg_owner_47d291821904 BEFORE UPDATE ON customer_property_reference FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('owner_user_id');
ALTER TABLE "customer_property_quote" ADD CONSTRAINT "nsg_7508fe859fc172460d" FOREIGN KEY ("property_id","owner_user_id") REFERENCES "customer_property" ("id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "customer_property_quote" ADD CONSTRAINT "nsg_ac3daa0732e4fa61f7" FOREIGN KEY ("unit_id","owner_user_id") REFERENCES "customer_property_unit" ("id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "customer_property_quote" ADD CONSTRAINT "nsg_0072eb238046847956" FOREIGN KEY ("evidence_document_id","owner_user_id") REFERENCES "customer_evidence_document" ("id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "customer_property_quote" ADD CONSTRAINT "nsg_ddc88ed734941cfc27" FOREIGN KEY ("unit_id","property_id","owner_user_id") REFERENCES "customer_property_unit" ("id","property_id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
CREATE TRIGGER nsg_owner_178b7d6b79fc BEFORE UPDATE ON customer_property_quote FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('owner_user_id');
ALTER TABLE "customer_property_cost" ADD CONSTRAINT "nsg_749d246378aca24f1d" FOREIGN KEY ("property_id","owner_user_id") REFERENCES "customer_property" ("id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "customer_property_cost" ADD CONSTRAINT "nsg_43351899dd7a40a07c" FOREIGN KEY ("unit_id","owner_user_id") REFERENCES "customer_property_unit" ("id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "customer_property_cost" ADD CONSTRAINT "nsg_c69da55a50763475ba" FOREIGN KEY ("evidence_document_id","owner_user_id") REFERENCES "customer_evidence_document" ("id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "customer_property_cost" ADD CONSTRAINT "nsg_82834d9a5e7abe0276" FOREIGN KEY ("unit_id","property_id","owner_user_id") REFERENCES "customer_property_unit" ("id","property_id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "customer_property_cost" ADD CONSTRAINT "nsg_58d7aa902f16f53ad5" CHECK (jsonb_typeof("terms")='object' AND octet_length("terms"::text)<=1048576);
CREATE TRIGGER nsg_owner_9fa7fb0c7cc8 BEFORE UPDATE ON customer_property_cost FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('owner_user_id');
CREATE TRIGGER nsg_owner_c91b0f6178a3 BEFORE UPDATE ON simulation_scenario FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('owner_user_id');
ALTER TABLE "simulation_revision" ADD CONSTRAINT "nsg_220b2dede67e16b53e" FOREIGN KEY ("scenario_id","owner_user_id") REFERENCES "simulation_scenario" ("id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "simulation_revision" ADD CONSTRAINT "nsg_6d40feac1a99c8f1c9" CHECK (jsonb_typeof("household_snapshot")='object' AND octet_length("household_snapshot"::text)<=1048576);
ALTER TABLE "simulation_revision" ADD CONSTRAINT "nsg_708362dc7d1133801a" CHECK (jsonb_typeof("property_snapshot")='object' AND octet_length("property_snapshot"::text)<=1048576);
ALTER TABLE "simulation_revision" ADD CONSTRAINT "nsg_495b3e16263fa8b8a6" CHECK (jsonb_typeof("investment_snapshot")='object' AND octet_length("investment_snapshot"::text)<=1048576);
ALTER TABLE "simulation_revision" ADD CONSTRAINT "nsg_45c36e57d9e8e51c66" CHECK (jsonb_typeof("assumptions")='object' AND octet_length("assumptions"::text)<=1048576);
ALTER TABLE "simulation_revision" ADD CONSTRAINT "nsg_719829b5c1389e6e26" CHECK (jsonb_typeof("input_provenance")='object' AND octet_length("input_provenance"::text)<=1048576);
CREATE TRIGGER nsg_owner_2c4e8e2bdb7a BEFORE UPDATE ON simulation_revision FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('owner_user_id');
ALTER TABLE "simulation_market_input" ADD CONSTRAINT "nsg_19f632c67393684563" FOREIGN KEY ("revision_id","owner_user_id") REFERENCES "simulation_revision" ("id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
CREATE TRIGGER nsg_owner_feaedb97daa3 BEFORE UPDATE ON simulation_market_input FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('owner_user_id');
ALTER TABLE "simulation_run" ADD CONSTRAINT "nsg_40ee4eaf7827291054" FOREIGN KEY ("revision_id","owner_user_id") REFERENCES "simulation_revision" ("id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "simulation_run" ADD CONSTRAINT "nsg_7fc63820354cae3069" CHECK (jsonb_typeof("run_summary")='object' AND octet_length("run_summary"::text)<=1048576);
CREATE TRIGGER nsg_owner_8f7edaf271b8 BEFORE UPDATE ON simulation_run FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('owner_user_id');
ALTER TABLE "simulation_result" ADD CONSTRAINT "nsg_a65b80b949359af8a0" FOREIGN KEY ("run_id","owner_user_id") REFERENCES "simulation_run" ("id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "simulation_result" ADD CONSTRAINT "nsg_0e3c44a07b8bddadc9" CHECK (jsonb_typeof("details")='object' AND octet_length("details"::text)<=1048576);
CREATE TRIGGER nsg_owner_d7eef531bded BEFORE UPDATE ON simulation_result FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('owner_user_id');
ALTER TABLE "simulation_comparison" ADD CONSTRAINT "nsg_34ea83f8b865239acf" CHECK (jsonb_typeof("compatibility_summary")='object' AND octet_length("compatibility_summary"::text)<=1048576);
CREATE TRIGGER nsg_owner_1f2b685c148c BEFORE UPDATE ON simulation_comparison FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('owner_user_id');
ALTER TABLE "simulation_comparison_item" ADD CONSTRAINT "nsg_1bdf26ad55ec3db429" FOREIGN KEY ("comparison_id","owner_user_id") REFERENCES "simulation_comparison" ("id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "simulation_comparison_item" ADD CONSTRAINT "nsg_ea42e31915b1bb34c0" FOREIGN KEY ("run_id","owner_user_id") REFERENCES "simulation_run" ("id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
CREATE TRIGGER nsg_owner_145d9fcf18b3 BEFORE UPDATE ON simulation_comparison_item FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('owner_user_id');
ALTER TABLE "simulation_rule_evidence" ADD CONSTRAINT "nsg_65a55cde88785d8368" FOREIGN KEY ("revision_id","owner_user_id") REFERENCES "simulation_revision" ("id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "simulation_rule_evidence" ADD CONSTRAINT "nsg_c34018353132aa631c" FOREIGN KEY ("private_document_id","owner_user_id") REFERENCES "customer_evidence_document" ("id","owner_user_id") ON DELETE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "simulation_rule_evidence" ADD CONSTRAINT "nsg_f6d4c3bf9a40565583" CHECK (jsonb_typeof("evidence_summary")='object' AND octet_length("evidence_summary"::text)<=1048576);
CREATE TRIGGER nsg_owner_2e2da917d29a BEFORE UPDATE ON simulation_rule_evidence FOR EACH ROW EXECUTE FUNCTION ns_md_identity_guard('owner_user_id');
ALTER TABLE "market_data_spatial_feature" ADD CONSTRAINT "nsg_ef3a288c99d2d300f3" CHECK (native_geom IS NULL OR ST_SRID(native_geom)=native_srid);
ALTER TABLE "market_data_spatial_feature" ADD CONSTRAINT "nsg_61258398274a22a328" CHECK (analysis_geom IS NULL OR (ST_SRID(analysis_geom)=26912 AND quality_details ? 'analysis_transform'));
ALTER TABLE "market_data_spatial_feature" ADD CONSTRAINT "nsg_88aed26f990c82fbc9" CHECK (NOT property_eligible);
ALTER TABLE "market_data_address_parcel_match" ADD CONSTRAINT "nsg_6f2d757125064d2ece" CHECK (NOT property_specific_use_approved);
ALTER TABLE "market_data_parcel_tax_group" ADD CONSTRAINT "nsg_e3831250fd61fdb08f" CHECK (NOT property_specific_use_approved AND NOT assessment_year_verified);
ALTER TABLE "market_data_zip_county_crosswalk" ADD CONSTRAINT "nsg_0306347bda76278317" CHECK (NOT property_specific_use_approved);
ALTER TABLE "market_data_zip_county_crosswalk" ADD CONSTRAINT "nsg_5bcb2b0942dc71e087" CHECK (source_quarter BETWEEN 1 AND 4);
ALTER TABLE "market_data_zip_county_crosswalk" ADD CONSTRAINT "nsg_9d26c4e60d9364e065" CHECK (res_ratio BETWEEN 0 AND 1 AND bus_ratio BETWEEN 0 AND 1 AND oth_ratio BETWEEN 0 AND 1 AND tot_ratio BETWEEN 0 AND 1);
ALTER TABLE "market_data_instrument" ADD CONSTRAINT "nsg_e6446a0077e5e72fc4" CHECK (identity_kind<>'research_universe' OR (source_tradable IS FALSE AND usage_restriction='research_only'));
ALTER TABLE "customer_property_cost" ADD CONSTRAINT "nsg_f62a5d45c7e59fe4c3" CHECK ((amount IS NULL) <> (rate_percent IS NULL));
ALTER TABLE "customer_property_cost" ADD CONSTRAINT "nsg_95d60ea1a22599226c" CHECK (amount IS NULL OR amount>=0);
ALTER TABLE "customer_property_cost" ADD CONSTRAINT "nsg_0dacf274dacd89cf7e" CHECK (rate_percent IS NULL OR (rate_percent>=0 AND rate_base IS NOT NULL));
ALTER TABLE "customer_property_cost" ADD CONSTRAINT "nsg_03af774c6de52aa6b1" CHECK ((tax_year IS NULL AND assessment_year IS NULL AND taxable_value IS NULL) OR cost_code='property_tax');
ALTER TABLE "customer_position" ADD CONSTRAINT "nsg_5d74c20a488c85819f" CHECK (quantity>=0);
ALTER TABLE "customer_position" ADD CONSTRAINT "nsg_71fc3e1d0a1040ea60" CHECK (cost_basis IS NULL OR cost_basis>=0);
ALTER TABLE "customer_property_unit" ADD CONSTRAINT "nsg_1984297b252b528e95" CHECK (bedrooms IS NULL OR bedrooms>=0);
ALTER TABLE "customer_product_quote" ADD CONSTRAINT "nsg_6b9179567372a28a2e" CHECK (quote_kind='loan' OR (loan_principal IS NULL AND loan_term_months IS NULL AND points_percent IS NULL));
ALTER TABLE "customer_product_quote" ADD CONSTRAINT "nsg_b072990dd0b66ce509" CHECK (loan_principal IS NULL OR loan_principal>=0);
ALTER TABLE "customer_product_quote" ADD CONSTRAINT "nsg_9a9c7bd59325841014" CHECK (loan_term_months IS NULL OR loan_term_months>0);
ALTER TABLE "customer_product_quote" ADD CONSTRAINT "nsg_5a080c8e780cc50aa1" CHECK (points_percent IS NULL OR points_percent>=0);
ALTER TABLE "simulation_revision" ADD CONSTRAINT "nsg_df511d689da9219212" CHECK (horizon_months>0);
ALTER TABLE "simulation_revision" ADD CONSTRAINT "nsg_91f0d7803da9ecd0fa" CHECK (octet_length(household_snapshot::text)+octet_length(property_snapshot::text)+octet_length(investment_snapshot::text)+octet_length(assumptions::text)+octet_length(input_provenance::text)<=4194304);
ALTER TABLE "simulation_result" ADD CONSTRAINT "nsg_498f3863396339535e" CHECK ((value_state='available' AND value IS NOT NULL) OR (value_state IN('unavailable','not_applicable') AND value IS NULL));
ALTER TABLE "simulation_result" ADD CONSTRAINT "nsg_55fd58ca4b82faaa33" CHECK (unit NOT IN('USD','usd','currency','money') OR currency IS NOT NULL);
ALTER TABLE "simulation_rule_evidence" ADD CONSTRAINT "nsg_6a178c98c474e84c6a" CHECK (private_document_id IS NULL OR public_artifact_id IS NULL);
ALTER TABLE "simulation_rule_evidence" ADD CONSTRAINT "nsg_867092d7c6918c972a" CHECK (review_state<>'reviewed' OR (reviewed_at IS NOT NULL AND (private_document_id IS NOT NULL OR public_artifact_id IS NOT NULL)));
ALTER TABLE "market_data_housing_segment" ADD CONSTRAINT "nsg_4d59cd58c1af8da5d7" CHECK ((bedroom_definition IN('unsegmented','unreported') AND bedrooms_min IS NULL AND bedrooms_max IS NULL) OR (bedroom_definition='exact' AND bedrooms_min>=0 AND bedrooms_min=bedrooms_max) OR (bedroom_definition='range' AND bedrooms_min>=0 AND bedrooms_max>=bedrooms_min) OR (bedroom_definition='open_ended' AND bedrooms_min>=0 AND bedrooms_max IS NULL));
ALTER TABLE "customer_property" ADD CONSTRAINT "nsg_374fa2a367087a0255" CHECK ((bedroom_definition IN('unsegmented','unreported') AND bedrooms_min IS NULL AND bedrooms_max IS NULL) OR (bedroom_definition='exact' AND bedrooms_min>=0 AND bedrooms_min=bedrooms_max) OR (bedroom_definition='range' AND bedrooms_min>=0 AND bedrooms_max>=bedrooms_min) OR (bedroom_definition='open_ended' AND bedrooms_min>=0 AND bedrooms_max IS NULL));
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

CREATE TRIGGER nsg_insert AFTER INSERT ON market_data_spatial_layer REFERENCING NEW TABLE AS new_rows FOR EACH STATEMENT EXECUTE FUNCTION ns_foundation_children_insert('SELECT DISTINCT release_id FROM new_rows');
CREATE TRIGGER nsg_change BEFORE UPDATE OR DELETE ON market_data_spatial_layer FOR EACH ROW EXECUTE FUNCTION ns_foundation_child_change('release_id','SELECT $1::bigint');
CREATE TRIGGER nsg_insert AFTER INSERT ON market_data_geography_relation REFERENCING NEW TABLE AS new_rows FOR EACH STATEMENT EXECUTE FUNCTION ns_foundation_children_insert('SELECT DISTINCT release_id FROM new_rows');
CREATE TRIGGER nsg_change BEFORE UPDATE OR DELETE ON market_data_geography_relation FOR EACH ROW EXECUTE FUNCTION ns_foundation_child_change('release_id','SELECT $1::bigint');
CREATE TRIGGER nsg_insert AFTER INSERT ON market_data_coverage_policy REFERENCING NEW TABLE AS new_rows FOR EACH STATEMENT EXECUTE FUNCTION ns_foundation_children_insert('SELECT DISTINCT release_id FROM new_rows');
CREATE TRIGGER nsg_change BEFORE UPDATE OR DELETE ON market_data_coverage_policy FOR EACH ROW EXECUTE FUNCTION ns_foundation_child_change('release_id','SELECT $1::bigint');
CREATE TRIGGER nsg_insert AFTER INSERT ON market_data_address_parcel_match REFERENCING NEW TABLE AS new_rows FOR EACH STATEMENT EXECUTE FUNCTION ns_foundation_children_insert('SELECT DISTINCT release_id FROM new_rows');
CREATE TRIGGER nsg_change BEFORE UPDATE OR DELETE ON market_data_address_parcel_match FOR EACH ROW EXECUTE FUNCTION ns_foundation_child_change('release_id','SELECT $1::bigint');
CREATE TRIGGER nsg_insert AFTER INSERT ON market_data_parcel_tax_group REFERENCING NEW TABLE AS new_rows FOR EACH STATEMENT EXECUTE FUNCTION ns_foundation_children_insert('SELECT DISTINCT release_id FROM new_rows');
CREATE TRIGGER nsg_change BEFORE UPDATE OR DELETE ON market_data_parcel_tax_group FOR EACH ROW EXECUTE FUNCTION ns_foundation_child_change('release_id','SELECT $1::bigint');
CREATE TRIGGER nsg_insert AFTER INSERT ON market_data_zip_county_crosswalk REFERENCING NEW TABLE AS new_rows FOR EACH STATEMENT EXECUTE FUNCTION ns_foundation_children_insert('SELECT DISTINCT release_id FROM new_rows');
CREATE TRIGGER nsg_change BEFORE UPDATE OR DELETE ON market_data_zip_county_crosswalk FOR EACH ROW EXECUTE FUNCTION ns_foundation_child_change('release_id','SELECT $1::bigint');
CREATE TRIGGER nsg_insert AFTER INSERT ON market_data_tax_nomenclature REFERENCING NEW TABLE AS new_rows FOR EACH STATEMENT EXECUTE FUNCTION ns_foundation_children_insert('SELECT DISTINCT release_id FROM new_rows');
CREATE TRIGGER nsg_change BEFORE UPDATE OR DELETE ON market_data_tax_nomenclature FOR EACH ROW EXECUTE FUNCTION ns_foundation_child_change('release_id','SELECT $1::bigint');
CREATE TRIGGER nsg_insert AFTER INSERT ON market_data_spatial_feature REFERENCING NEW TABLE AS new_rows FOR EACH STATEMENT EXECUTE FUNCTION ns_foundation_children_insert('SELECT DISTINCT p.release_id FROM new_rows n JOIN market_data_spatial_layer p ON p.id=n.layer_id');
CREATE TRIGGER nsg_change BEFORE UPDATE OR DELETE ON market_data_spatial_feature FOR EACH ROW EXECUTE FUNCTION ns_foundation_child_change('layer_id','SELECT release_id FROM market_data_spatial_layer WHERE id=$1');
CREATE TRIGGER nsg_insert AFTER INSERT ON market_data_coverage_rule REFERENCING NEW TABLE AS new_rows FOR EACH STATEMENT EXECUTE FUNCTION ns_foundation_children_insert('SELECT DISTINCT p.release_id FROM new_rows n JOIN market_data_coverage_policy p ON p.id=n.policy_id');
CREATE TRIGGER nsg_change BEFORE UPDATE OR DELETE ON market_data_coverage_rule FOR EACH ROW EXECUTE FUNCTION ns_foundation_child_change('policy_id','SELECT release_id FROM market_data_coverage_policy WHERE id=$1');
CREATE TRIGGER nsg_insert AFTER INSERT ON market_data_address_parcel_candidate REFERENCING NEW TABLE AS new_rows FOR EACH STATEMENT EXECUTE FUNCTION ns_foundation_children_insert('SELECT DISTINCT p.release_id FROM new_rows n JOIN market_data_address_parcel_match p ON p.id=n.match_id');
CREATE TRIGGER nsg_change BEFORE UPDATE OR DELETE ON market_data_address_parcel_candidate FOR EACH ROW EXECUTE FUNCTION ns_foundation_child_change('match_id','SELECT release_id FROM market_data_address_parcel_match WHERE id=$1');
CREATE TRIGGER nsg_insert AFTER INSERT ON market_data_parcel_tax_candidate_key REFERENCING NEW TABLE AS new_rows FOR EACH STATEMENT EXECUTE FUNCTION ns_foundation_children_insert('SELECT DISTINCT p.release_id FROM new_rows n JOIN market_data_parcel_tax_group p ON p.id=n.group_id');
CREATE TRIGGER nsg_change BEFORE UPDATE OR DELETE ON market_data_parcel_tax_candidate_key FOR EACH ROW EXECUTE FUNCTION ns_foundation_child_change('group_id','SELECT release_id FROM market_data_parcel_tax_group WHERE id=$1');
CREATE TRIGGER nsg_insert AFTER INSERT ON market_data_geography_feature REFERENCING NEW TABLE AS new_rows FOR EACH STATEMENT EXECUTE FUNCTION ns_foundation_children_insert('SELECT DISTINCT l.release_id FROM new_rows n JOIN market_data_spatial_feature f ON f.id=n.feature_id JOIN market_data_spatial_layer l ON l.id=f.layer_id');
CREATE TRIGGER nsg_change BEFORE UPDATE OR DELETE ON market_data_geography_feature FOR EACH ROW EXECUTE FUNCTION ns_foundation_child_change('feature_id','SELECT l.release_id FROM market_data_spatial_feature f JOIN market_data_spatial_layer l ON l.id=f.layer_id WHERE f.id=$1');
CREATE TRIGGER nsg_immutable BEFORE UPDATE OR DELETE ON market_data_acquisition_event FOR EACH ROW EXECUTE FUNCTION ns_md_immutable_guard();
CREATE TRIGGER nsg_immutable BEFORE UPDATE OR DELETE ON market_data_housing_segment FOR EACH ROW EXECUTE FUNCTION ns_md_immutable_guard();
CREATE TRIGGER nsg_immutable BEFORE UPDATE OR DELETE ON market_data_instrument FOR EACH ROW EXECUTE FUNCTION ns_md_immutable_guard();
CREATE TRIGGER nsg_immutable BEFORE UPDATE OR DELETE ON market_data_instrument_series FOR EACH ROW EXECUTE FUNCTION ns_md_immutable_guard();
CREATE TRIGGER nsg_private BEFORE INSERT OR UPDATE OR DELETE ON simulation_scenario FOR EACH ROW EXECUTE FUNCTION ns_foundation_private_guard();
CREATE TRIGGER nsg_private BEFORE INSERT OR UPDATE OR DELETE ON simulation_revision FOR EACH ROW EXECUTE FUNCTION ns_foundation_private_guard();
CREATE TRIGGER nsg_private BEFORE INSERT OR UPDATE OR DELETE ON simulation_market_input FOR EACH ROW EXECUTE FUNCTION ns_foundation_private_guard();
CREATE TRIGGER nsg_private BEFORE INSERT OR UPDATE OR DELETE ON simulation_run FOR EACH ROW EXECUTE FUNCTION ns_foundation_private_guard();
CREATE TRIGGER nsg_private BEFORE INSERT OR UPDATE OR DELETE ON simulation_result FOR EACH ROW EXECUTE FUNCTION ns_foundation_private_guard();
CREATE TRIGGER nsg_private BEFORE INSERT OR UPDATE OR DELETE ON simulation_comparison FOR EACH ROW EXECUTE FUNCTION ns_foundation_private_guard();
CREATE TRIGGER nsg_private BEFORE INSERT OR UPDATE OR DELETE ON simulation_comparison_item FOR EACH ROW EXECUTE FUNCTION ns_foundation_private_guard();
CREATE TRIGGER nsg_private BEFORE INSERT OR UPDATE OR DELETE ON simulation_rule_evidence FOR EACH ROW EXECUTE FUNCTION ns_foundation_private_guard();
CREATE OR REPLACE FUNCTION ns_md_staging_guard() RETURNS trigger LANGUAGE plpgsql AS $$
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
    expected_kind := CASE NEW.role WHEN 'manifest' THEN 'manifest' WHEN 'prepared_observations' THEN 'prepared' WHEN 'prepared_spatial' THEN 'prepared' WHEN 'prepared_reference' THEN 'prepared' WHEN 'prepared_relations' THEN 'prepared' ELSE NULL END;
    IF expected_kind IS NOT NULL AND EXISTS (
      SELECT 1 FROM market_data_dataartifact WHERE id = NEW.artifact_id AND kind <> expected_kind
    ) THEN
      RAISE EXCEPTION 'Release artifact kind does not match required role' USING ERRCODE = '23514';
    END IF;
  END IF;
  RETURN NEW;
END $$;
CREATE OR REPLACE FUNCTION ns_md_publication_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE candidate_dataset bigint; candidate_state text;
BEGIN
  IF EXISTS(SELECT 1 FROM market_data_datasetrelease WHERE id=NEW.active_release_id AND contract_version='northstar-table-files/v1') THEN
    RAISE EXCEPTION 'Research table-file imports are not publication-approved' USING ERRCODE='23514';
  END IF;
  -- Lock the parent that exists even for a concurrent first publication.
  PERFORM id FROM market_data_marketdataset WHERE id = NEW.dataset_id FOR UPDATE;
  SELECT dataset_id, validation_state INTO candidate_dataset, candidate_state
    FROM market_data_datasetrelease WHERE id = NEW.active_release_id FOR SHARE;
  IF candidate_dataset IS DISTINCT FROM NEW.dataset_id OR candidate_state IS DISTINCT FROM 'validated' THEN
    RAISE EXCEPTION 'Publication requires a validated release from this dataset' USING ERRCODE = '23514';
  END IF;
  RETURN NEW;
END $$;
"""

REVERSE_SQL = r"""
CREATE OR REPLACE FUNCTION ns_md_publication_guard() RETURNS trigger LANGUAGE plpgsql AS $$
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
CREATE OR REPLACE FUNCTION ns_md_staging_guard() RETURNS trigger LANGUAGE plpgsql AS $$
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
CREATE OR REPLACE FUNCTION ns_md_release_guard() RETURNS trigger LANGUAGE plpgsql AS $$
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
DROP TRIGGER IF EXISTS nsg_immutable ON market_data_instrument_series;
DROP TRIGGER IF EXISTS nsg_immutable ON market_data_instrument;
DROP TRIGGER IF EXISTS nsg_immutable ON market_data_housing_segment;
DROP TRIGGER IF EXISTS nsg_immutable ON market_data_acquisition_event;
DROP FUNCTION IF EXISTS ns_foundation_children_insert() CASCADE; DROP FUNCTION IF EXISTS ns_foundation_child_change() CASCADE; DROP FUNCTION IF EXISTS ns_foundation_private_guard() CASCADE;
ALTER TABLE "customer_property" DROP CONSTRAINT IF EXISTS "nsg_374fa2a367087a0255";
ALTER TABLE "market_data_housing_segment" DROP CONSTRAINT IF EXISTS "nsg_4d59cd58c1af8da5d7";
ALTER TABLE "simulation_rule_evidence" DROP CONSTRAINT IF EXISTS "nsg_867092d7c6918c972a";
ALTER TABLE "simulation_rule_evidence" DROP CONSTRAINT IF EXISTS "nsg_6a178c98c474e84c6a";
ALTER TABLE "simulation_result" DROP CONSTRAINT IF EXISTS "nsg_55fd58ca4b82faaa33";
ALTER TABLE "simulation_result" DROP CONSTRAINT IF EXISTS "nsg_498f3863396339535e";
ALTER TABLE "simulation_revision" DROP CONSTRAINT IF EXISTS "nsg_91f0d7803da9ecd0fa";
ALTER TABLE "simulation_revision" DROP CONSTRAINT IF EXISTS "nsg_df511d689da9219212";
ALTER TABLE "customer_product_quote" DROP CONSTRAINT IF EXISTS "nsg_5a080c8e780cc50aa1";
ALTER TABLE "customer_product_quote" DROP CONSTRAINT IF EXISTS "nsg_9a9c7bd59325841014";
ALTER TABLE "customer_product_quote" DROP CONSTRAINT IF EXISTS "nsg_b072990dd0b66ce509";
ALTER TABLE "customer_product_quote" DROP CONSTRAINT IF EXISTS "nsg_6b9179567372a28a2e";
ALTER TABLE "customer_property_unit" DROP CONSTRAINT IF EXISTS "nsg_1984297b252b528e95";
ALTER TABLE "customer_position" DROP CONSTRAINT IF EXISTS "nsg_71fc3e1d0a1040ea60";
ALTER TABLE "customer_position" DROP CONSTRAINT IF EXISTS "nsg_5d74c20a488c85819f";
ALTER TABLE "customer_property_cost" DROP CONSTRAINT IF EXISTS "nsg_03af774c6de52aa6b1";
ALTER TABLE "customer_property_cost" DROP CONSTRAINT IF EXISTS "nsg_0dacf274dacd89cf7e";
ALTER TABLE "customer_property_cost" DROP CONSTRAINT IF EXISTS "nsg_95d60ea1a22599226c";
ALTER TABLE "customer_property_cost" DROP CONSTRAINT IF EXISTS "nsg_f62a5d45c7e59fe4c3";
ALTER TABLE "market_data_instrument" DROP CONSTRAINT IF EXISTS "nsg_e6446a0077e5e72fc4";
ALTER TABLE "market_data_zip_county_crosswalk" DROP CONSTRAINT IF EXISTS "nsg_9d26c4e60d9364e065";
ALTER TABLE "market_data_zip_county_crosswalk" DROP CONSTRAINT IF EXISTS "nsg_5bcb2b0942dc71e087";
ALTER TABLE "market_data_zip_county_crosswalk" DROP CONSTRAINT IF EXISTS "nsg_0306347bda76278317";
ALTER TABLE "market_data_parcel_tax_group" DROP CONSTRAINT IF EXISTS "nsg_e3831250fd61fdb08f";
ALTER TABLE "market_data_address_parcel_match" DROP CONSTRAINT IF EXISTS "nsg_6f2d757125064d2ece";
ALTER TABLE "market_data_spatial_feature" DROP CONSTRAINT IF EXISTS "nsg_88aed26f990c82fbc9";
ALTER TABLE "market_data_spatial_feature" DROP CONSTRAINT IF EXISTS "nsg_61258398274a22a328";
ALTER TABLE "market_data_spatial_feature" DROP CONSTRAINT IF EXISTS "nsg_ef3a288c99d2d300f3";
DROP TRIGGER IF EXISTS nsg_owner_2e2da917d29a ON simulation_rule_evidence;
ALTER TABLE "simulation_rule_evidence" DROP CONSTRAINT IF EXISTS "nsg_f6d4c3bf9a40565583";
ALTER TABLE "simulation_rule_evidence" DROP CONSTRAINT IF EXISTS "nsg_c34018353132aa631c";
ALTER TABLE "simulation_rule_evidence" DROP CONSTRAINT IF EXISTS "nsg_65a55cde88785d8368";
DROP TRIGGER IF EXISTS nsg_owner_145d9fcf18b3 ON simulation_comparison_item;
ALTER TABLE "simulation_comparison_item" DROP CONSTRAINT IF EXISTS "nsg_ea42e31915b1bb34c0";
ALTER TABLE "simulation_comparison_item" DROP CONSTRAINT IF EXISTS "nsg_1bdf26ad55ec3db429";
DROP TRIGGER IF EXISTS nsg_owner_1f2b685c148c ON simulation_comparison;
ALTER TABLE "simulation_comparison" DROP CONSTRAINT IF EXISTS "nsg_34ea83f8b865239acf";
DROP TRIGGER IF EXISTS nsg_owner_d7eef531bded ON simulation_result;
ALTER TABLE "simulation_result" DROP CONSTRAINT IF EXISTS "nsg_0e3c44a07b8bddadc9";
ALTER TABLE "simulation_result" DROP CONSTRAINT IF EXISTS "nsg_a65b80b949359af8a0";
DROP TRIGGER IF EXISTS nsg_owner_8f7edaf271b8 ON simulation_run;
ALTER TABLE "simulation_run" DROP CONSTRAINT IF EXISTS "nsg_7fc63820354cae3069";
ALTER TABLE "simulation_run" DROP CONSTRAINT IF EXISTS "nsg_40ee4eaf7827291054";
DROP TRIGGER IF EXISTS nsg_owner_feaedb97daa3 ON simulation_market_input;
ALTER TABLE "simulation_market_input" DROP CONSTRAINT IF EXISTS "nsg_19f632c67393684563";
DROP TRIGGER IF EXISTS nsg_owner_2c4e8e2bdb7a ON simulation_revision;
ALTER TABLE "simulation_revision" DROP CONSTRAINT IF EXISTS "nsg_719829b5c1389e6e26";
ALTER TABLE "simulation_revision" DROP CONSTRAINT IF EXISTS "nsg_45c36e57d9e8e51c66";
ALTER TABLE "simulation_revision" DROP CONSTRAINT IF EXISTS "nsg_495b3e16263fa8b8a6";
ALTER TABLE "simulation_revision" DROP CONSTRAINT IF EXISTS "nsg_708362dc7d1133801a";
ALTER TABLE "simulation_revision" DROP CONSTRAINT IF EXISTS "nsg_6d40feac1a99c8f1c9";
ALTER TABLE "simulation_revision" DROP CONSTRAINT IF EXISTS "nsg_220b2dede67e16b53e";
DROP TRIGGER IF EXISTS nsg_owner_c91b0f6178a3 ON simulation_scenario;
DROP TRIGGER IF EXISTS nsg_owner_9fa7fb0c7cc8 ON customer_property_cost;
ALTER TABLE "customer_property_cost" DROP CONSTRAINT IF EXISTS "nsg_58d7aa902f16f53ad5";
ALTER TABLE "customer_property_cost" DROP CONSTRAINT IF EXISTS "nsg_82834d9a5e7abe0276";
ALTER TABLE "customer_property_cost" DROP CONSTRAINT IF EXISTS "nsg_c69da55a50763475ba";
ALTER TABLE "customer_property_cost" DROP CONSTRAINT IF EXISTS "nsg_43351899dd7a40a07c";
ALTER TABLE "customer_property_cost" DROP CONSTRAINT IF EXISTS "nsg_749d246378aca24f1d";
DROP TRIGGER IF EXISTS nsg_owner_178b7d6b79fc ON customer_property_quote;
ALTER TABLE "customer_property_quote" DROP CONSTRAINT IF EXISTS "nsg_ddc88ed734941cfc27";
ALTER TABLE "customer_property_quote" DROP CONSTRAINT IF EXISTS "nsg_0072eb238046847956";
ALTER TABLE "customer_property_quote" DROP CONSTRAINT IF EXISTS "nsg_ac3daa0732e4fa61f7";
ALTER TABLE "customer_property_quote" DROP CONSTRAINT IF EXISTS "nsg_7508fe859fc172460d";
DROP TRIGGER IF EXISTS nsg_owner_47d291821904 ON customer_property_reference;
ALTER TABLE "customer_property_reference" DROP CONSTRAINT IF EXISTS "nsg_b3e85fe6e5d4167971";
ALTER TABLE "customer_property_reference" DROP CONSTRAINT IF EXISTS "nsg_5d03925ce7256972c1";
DROP TRIGGER IF EXISTS nsg_owner_3a03c021373c ON customer_property_unit;
ALTER TABLE "customer_property_unit" DROP CONSTRAINT IF EXISTS "nsg_aeddf73a391d1aa0de";
DROP TRIGGER IF EXISTS nsg_owner_82aeb2fa9bb1 ON customer_property;
DROP TRIGGER IF EXISTS nsg_owner_54e8e578bfe6 ON customer_product_quote;
ALTER TABLE "customer_product_quote" DROP CONSTRAINT IF EXISTS "nsg_9afc63d4f3b2fb3af1";
ALTER TABLE "customer_product_quote" DROP CONSTRAINT IF EXISTS "nsg_ad8ca543dd64047a5c";
ALTER TABLE "customer_product_quote" DROP CONSTRAINT IF EXISTS "nsg_b713c18ce0a355a509";
DROP TRIGGER IF EXISTS nsg_owner_682ee9b339ea ON customer_position;
ALTER TABLE "customer_position" DROP CONSTRAINT IF EXISTS "nsg_25224d3012a2692a7a";
ALTER TABLE "customer_position" DROP CONSTRAINT IF EXISTS "nsg_608beab975732ad189";
ALTER TABLE "market_data_instrument" DROP CONSTRAINT IF EXISTS "nsg_f8a73d86cee27d7210";
ALTER TABLE "market_data_coverage_rule" DROP CONSTRAINT IF EXISTS "nsg_f0d1ab51b1f76ebb02";
ALTER TABLE "market_data_geography_relation" DROP CONSTRAINT IF EXISTS "nsg_dd6ce1675b22fa72c1";
ALTER TABLE "market_data_spatial_feature" DROP CONSTRAINT IF EXISTS "nsg_0bd71bcd586e9df7ee";
ALTER TABLE "market_data_spatial_feature" DROP CONSTRAINT IF EXISTS "nsg_c8eaae8cd81482a4b8";
ALTER TABLE "market_data_spatial_feature" DROP CONSTRAINT IF EXISTS "nsg_3781c449260c393461";
ALTER TABLE "market_data_spatial_layer" DROP CONSTRAINT IF EXISTS "nsg_af1275d226c59fb9c7";
ALTER TABLE "market_data_acquisition_event" DROP CONSTRAINT IF EXISTS "nsg_a387f2a0ebd86848e9";
DROP TRIGGER IF EXISTS nsg_owner_344f50574ad4 ON customer_tax_profile;
ALTER TABLE "customer_tax_profile" DROP CONSTRAINT IF EXISTS "nsg_4226949db29e263a9a";
DROP TRIGGER IF EXISTS nsg_owner_416b45b31718 ON customer_goal_allocation;
ALTER TABLE "customer_goal_allocation" DROP CONSTRAINT IF EXISTS "nsg_392a512dc7d3d9e444";
ALTER TABLE "customer_goal_allocation" DROP CONSTRAINT IF EXISTS "nsg_36d5961dc9e06d27fd";
DROP TRIGGER IF EXISTS nsg_owner_95cc72dd9779 ON customer_budget_line;
ALTER TABLE "customer_budget_line" DROP CONSTRAINT IF EXISTS "nsg_3e64169b99f0829fed";
ALTER TABLE "customer_budget_line" DROP CONSTRAINT IF EXISTS "nsg_256c49f35871f375d0";
DROP TRIGGER IF EXISTS nsg_owner_d7e98d7e0310 ON customer_budget;
DROP TRIGGER IF EXISTS nsg_owner_fb013d04923f ON customer_goal;
DROP TRIGGER IF EXISTS nsg_owner_95127205042d ON customer_liability_terms;
ALTER TABLE "customer_liability_terms" DROP CONSTRAINT IF EXISTS "nsg_bab943bb0d2dc8b73b";
ALTER TABLE "customer_liability_terms" DROP CONSTRAINT IF EXISTS "nsg_732970ccb2270a1823";
DROP TRIGGER IF EXISTS nsg_owner_0360ee3ef3c8 ON customer_expense;
DROP TRIGGER IF EXISTS nsg_owner_cf73d538025f ON customer_income_stream;
DROP TRIGGER IF EXISTS nsg_owner_84fe071f2bcd ON customer_account_balance;
ALTER TABLE "customer_account_balance" DROP CONSTRAINT IF EXISTS "nsg_42aea1315864ecdb8a";
ALTER TABLE "customer_account_balance" DROP CONSTRAINT IF EXISTS "nsg_34e45d0c696bb868c7";
DROP TRIGGER IF EXISTS nsg_owner_14ad1a6dced8 ON customer_financial_account;
DROP TRIGGER IF EXISTS nsg_owner_58abb728a4e6 ON customer_evidence_document;
DROP TRIGGER IF EXISTS nsg_owner_8c51a546d2fa ON customer_profile;
ALTER TABLE "customer_profile" DROP CONSTRAINT IF EXISTS "nsg_7e967021d4dc209a02";
"""

class Migration(migrations.Migration):
    dependencies = [('market_data', '0006_alter_acquisitionevent_dataset_and_more'), ('customer', '0002_alter_accountbalance_account_alter_budget_owner_user_and_more'), ('simulation', '0002_alter_comparisonitem_comparison_and_more')]
    operations = [migrations.RunSQL(SQL, REVERSE_SQL)]
