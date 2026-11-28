"""Honor documented JSON limits and explicit NULL bedroom/identity semantics."""
from django.db import migrations

SQL = r"""
ALTER TABLE customer_profile DROP CONSTRAINT nsg_7e967021d4dc209a02;
ALTER TABLE customer_profile ADD CONSTRAINT nsg_7e967021d4dc209a02 CHECK (jsonb_typeof(onboarding_answers)='object' AND octet_length(onboarding_answers::text)<=65536);
ALTER TABLE customer_tax_profile DROP CONSTRAINT nsg_4226949db29e263a9a;
ALTER TABLE customer_tax_profile ADD CONSTRAINT nsg_4226949db29e263a9a CHECK (jsonb_typeof(account_and_ownership_facts)='object' AND octet_length(account_and_ownership_facts::text)<=65536);
ALTER TABLE market_data_acquisition_event DROP CONSTRAINT nsg_a387f2a0ebd86848e9;
ALTER TABLE market_data_acquisition_event ADD CONSTRAINT nsg_a387f2a0ebd86848e9 CHECK (jsonb_typeof(receipt_metadata)='object' AND octet_length(receipt_metadata::text)<=16384);
ALTER TABLE market_data_spatial_layer DROP CONSTRAINT nsg_af1275d226c59fb9c7;
ALTER TABLE market_data_spatial_layer ADD CONSTRAINT nsg_af1275d226c59fb9c7 CHECK (jsonb_typeof(descriptor)='object' AND octet_length(descriptor::text)<=131072);
ALTER TABLE market_data_spatial_feature DROP CONSTRAINT nsg_c8eaae8cd81482a4b8;
ALTER TABLE market_data_spatial_feature ADD CONSTRAINT nsg_c8eaae8cd81482a4b8 CHECK (jsonb_typeof(native_attributes)='object' AND octet_length(native_attributes::text)<=131072);
ALTER TABLE market_data_spatial_feature DROP CONSTRAINT nsg_0bd71bcd586e9df7ee;
ALTER TABLE market_data_spatial_feature ADD CONSTRAINT nsg_0bd71bcd586e9df7ee CHECK (jsonb_typeof(quality_details)='object' AND octet_length(quality_details::text)<=32768);
ALTER TABLE market_data_geography_relation DROP CONSTRAINT nsg_dd6ce1675b22fa72c1;
ALTER TABLE market_data_geography_relation ADD CONSTRAINT nsg_dd6ce1675b22fa72c1 CHECK (jsonb_typeof(limitations)='object' AND octet_length(limitations::text)<=16384);
ALTER TABLE market_data_coverage_rule DROP CONSTRAINT nsg_f0d1ab51b1f76ebb02;
ALTER TABLE market_data_coverage_rule ADD CONSTRAINT nsg_f0d1ab51b1f76ebb02 CHECK (jsonb_typeof(source_flags)='object' AND octet_length(source_flags::text)<=16384);
ALTER TABLE market_data_instrument DROP CONSTRAINT nsg_f8a73d86cee27d7210;
ALTER TABLE market_data_instrument ADD CONSTRAINT nsg_f8a73d86cee27d7210 CHECK (jsonb_typeof(definition)='object' AND octet_length(definition::text)<=32768);
ALTER TABLE customer_product_quote DROP CONSTRAINT nsg_ad8ca543dd64047a5c;
ALTER TABLE customer_product_quote ADD CONSTRAINT nsg_ad8ca543dd64047a5c CHECK (jsonb_typeof(fees_and_liquidity)='object' AND octet_length(fees_and_liquidity::text)<=32768);
ALTER TABLE customer_product_quote DROP CONSTRAINT nsg_9afc63d4f3b2fb3af1;
ALTER TABLE customer_product_quote ADD CONSTRAINT nsg_9afc63d4f3b2fb3af1 CHECK (jsonb_typeof(contract_terms)='object' AND octet_length(contract_terms::text)<=65536);
ALTER TABLE customer_property_cost DROP CONSTRAINT nsg_58d7aa902f16f53ad5;
ALTER TABLE customer_property_cost ADD CONSTRAINT nsg_58d7aa902f16f53ad5 CHECK (jsonb_typeof(terms)='object' AND octet_length(terms::text)<=32768);
ALTER TABLE simulation_run DROP CONSTRAINT nsg_7fc63820354cae3069;
ALTER TABLE simulation_run ADD CONSTRAINT nsg_7fc63820354cae3069 CHECK (jsonb_typeof(run_summary)='object' AND octet_length(run_summary::text)<=65536);
ALTER TABLE simulation_result DROP CONSTRAINT nsg_0e3c44a07b8bddadc9;
ALTER TABLE simulation_result ADD CONSTRAINT nsg_0e3c44a07b8bddadc9 CHECK (jsonb_typeof(details)='object' AND octet_length(details::text)<=16384);
ALTER TABLE simulation_comparison DROP CONSTRAINT nsg_34ea83f8b865239acf;
ALTER TABLE simulation_comparison ADD CONSTRAINT nsg_34ea83f8b865239acf CHECK (jsonb_typeof(compatibility_summary)='object' AND octet_length(compatibility_summary::text)<=65536);
ALTER TABLE simulation_rule_evidence DROP CONSTRAINT nsg_f6d4c3bf9a40565583;
ALTER TABLE simulation_rule_evidence ADD CONSTRAINT nsg_f6d4c3bf9a40565583 CHECK (jsonb_typeof(evidence_summary)='object' AND octet_length(evidence_summary::text)<=65536);
ALTER TABLE market_data_housing_segment DROP CONSTRAINT nsg_4d59cd58c1af8da5d7;
ALTER TABLE market_data_housing_segment ADD CONSTRAINT nsg_4d59cd58c1af8da5d7 CHECK ((bedroom_definition IN('unsegmented','unreported') AND bedrooms_min IS NULL AND bedrooms_max IS NULL) OR (bedroom_definition='exact' AND bedrooms_min IS NOT NULL AND bedrooms_max IS NOT NULL AND bedrooms_min>=0 AND bedrooms_min=bedrooms_max) OR (bedroom_definition='range' AND bedrooms_min IS NOT NULL AND bedrooms_max IS NOT NULL AND bedrooms_min>=0 AND bedrooms_max>=bedrooms_min) OR (bedroom_definition='open_ended' AND bedrooms_min IS NOT NULL AND bedrooms_min>=0 AND bedrooms_max IS NULL));
ALTER TABLE customer_property DROP CONSTRAINT nsg_374fa2a367087a0255;
ALTER TABLE customer_property ADD CONSTRAINT nsg_374fa2a367087a0255 CHECK ((bedroom_definition IN('unsegmented','unreported') AND bedrooms_min IS NULL AND bedrooms_max IS NULL) OR (bedroom_definition='exact' AND bedrooms_min IS NOT NULL AND bedrooms_max IS NOT NULL AND bedrooms_min>=0 AND bedrooms_min=bedrooms_max) OR (bedroom_definition='range' AND bedrooms_min IS NOT NULL AND bedrooms_max IS NOT NULL AND bedrooms_min>=0 AND bedrooms_max>=bedrooms_min) OR (bedroom_definition='open_ended' AND bedrooms_min IS NOT NULL AND bedrooms_min>=0 AND bedrooms_max IS NULL));
ALTER TABLE market_data_instrument ADD CONSTRAINT ns_french_identity_type CHECK (namespace<>'french_research_universe' OR (identity_kind='research_universe' AND source_tradable IS FALSE AND usage_restriction='research_only'));
"""
REVERSE_SQL = r"""
ALTER TABLE customer_profile DROP CONSTRAINT nsg_7e967021d4dc209a02;
ALTER TABLE customer_profile ADD CONSTRAINT nsg_7e967021d4dc209a02 CHECK (jsonb_typeof(onboarding_answers)='object' AND octet_length(onboarding_answers::text)<=1048576);
ALTER TABLE customer_tax_profile DROP CONSTRAINT nsg_4226949db29e263a9a;
ALTER TABLE customer_tax_profile ADD CONSTRAINT nsg_4226949db29e263a9a CHECK (jsonb_typeof(account_and_ownership_facts)='object' AND octet_length(account_and_ownership_facts::text)<=1048576);
ALTER TABLE market_data_acquisition_event DROP CONSTRAINT nsg_a387f2a0ebd86848e9;
ALTER TABLE market_data_acquisition_event ADD CONSTRAINT nsg_a387f2a0ebd86848e9 CHECK (jsonb_typeof(receipt_metadata)='object' AND octet_length(receipt_metadata::text)<=1048576);
ALTER TABLE market_data_spatial_layer DROP CONSTRAINT nsg_af1275d226c59fb9c7;
ALTER TABLE market_data_spatial_layer ADD CONSTRAINT nsg_af1275d226c59fb9c7 CHECK (jsonb_typeof(descriptor)='object' AND octet_length(descriptor::text)<=1048576);
ALTER TABLE market_data_spatial_feature DROP CONSTRAINT nsg_c8eaae8cd81482a4b8;
ALTER TABLE market_data_spatial_feature ADD CONSTRAINT nsg_c8eaae8cd81482a4b8 CHECK (jsonb_typeof(native_attributes)='object' AND octet_length(native_attributes::text)<=1048576);
ALTER TABLE market_data_spatial_feature DROP CONSTRAINT nsg_0bd71bcd586e9df7ee;
ALTER TABLE market_data_spatial_feature ADD CONSTRAINT nsg_0bd71bcd586e9df7ee CHECK (jsonb_typeof(quality_details)='object' AND octet_length(quality_details::text)<=1048576);
ALTER TABLE market_data_geography_relation DROP CONSTRAINT nsg_dd6ce1675b22fa72c1;
ALTER TABLE market_data_geography_relation ADD CONSTRAINT nsg_dd6ce1675b22fa72c1 CHECK (jsonb_typeof(limitations)='object' AND octet_length(limitations::text)<=1048576);
ALTER TABLE market_data_coverage_rule DROP CONSTRAINT nsg_f0d1ab51b1f76ebb02;
ALTER TABLE market_data_coverage_rule ADD CONSTRAINT nsg_f0d1ab51b1f76ebb02 CHECK (jsonb_typeof(source_flags)='object' AND octet_length(source_flags::text)<=1048576);
ALTER TABLE market_data_instrument DROP CONSTRAINT nsg_f8a73d86cee27d7210;
ALTER TABLE market_data_instrument ADD CONSTRAINT nsg_f8a73d86cee27d7210 CHECK (jsonb_typeof(definition)='object' AND octet_length(definition::text)<=1048576);
ALTER TABLE customer_product_quote DROP CONSTRAINT nsg_ad8ca543dd64047a5c;
ALTER TABLE customer_product_quote ADD CONSTRAINT nsg_ad8ca543dd64047a5c CHECK (jsonb_typeof(fees_and_liquidity)='object' AND octet_length(fees_and_liquidity::text)<=1048576);
ALTER TABLE customer_product_quote DROP CONSTRAINT nsg_9afc63d4f3b2fb3af1;
ALTER TABLE customer_product_quote ADD CONSTRAINT nsg_9afc63d4f3b2fb3af1 CHECK (jsonb_typeof(contract_terms)='object' AND octet_length(contract_terms::text)<=1048576);
ALTER TABLE customer_property_cost DROP CONSTRAINT nsg_58d7aa902f16f53ad5;
ALTER TABLE customer_property_cost ADD CONSTRAINT nsg_58d7aa902f16f53ad5 CHECK (jsonb_typeof(terms)='object' AND octet_length(terms::text)<=1048576);
ALTER TABLE simulation_run DROP CONSTRAINT nsg_7fc63820354cae3069;
ALTER TABLE simulation_run ADD CONSTRAINT nsg_7fc63820354cae3069 CHECK (jsonb_typeof(run_summary)='object' AND octet_length(run_summary::text)<=1048576);
ALTER TABLE simulation_result DROP CONSTRAINT nsg_0e3c44a07b8bddadc9;
ALTER TABLE simulation_result ADD CONSTRAINT nsg_0e3c44a07b8bddadc9 CHECK (jsonb_typeof(details)='object' AND octet_length(details::text)<=1048576);
ALTER TABLE simulation_comparison DROP CONSTRAINT nsg_34ea83f8b865239acf;
ALTER TABLE simulation_comparison ADD CONSTRAINT nsg_34ea83f8b865239acf CHECK (jsonb_typeof(compatibility_summary)='object' AND octet_length(compatibility_summary::text)<=1048576);
ALTER TABLE simulation_rule_evidence DROP CONSTRAINT nsg_f6d4c3bf9a40565583;
ALTER TABLE simulation_rule_evidence ADD CONSTRAINT nsg_f6d4c3bf9a40565583 CHECK (jsonb_typeof(evidence_summary)='object' AND octet_length(evidence_summary::text)<=1048576);
ALTER TABLE market_data_housing_segment DROP CONSTRAINT nsg_4d59cd58c1af8da5d7;
ALTER TABLE market_data_housing_segment ADD CONSTRAINT nsg_4d59cd58c1af8da5d7 CHECK ((bedroom_definition IN('unsegmented','unreported') AND bedrooms_min IS NULL AND bedrooms_max IS NULL) OR (bedroom_definition='exact' AND bedrooms_min>=0 AND bedrooms_min=bedrooms_max) OR (bedroom_definition='range' AND bedrooms_min>=0 AND bedrooms_max>=bedrooms_min) OR (bedroom_definition='open_ended' AND bedrooms_min>=0 AND bedrooms_max IS NULL));
ALTER TABLE customer_property DROP CONSTRAINT nsg_374fa2a367087a0255;
ALTER TABLE customer_property ADD CONSTRAINT nsg_374fa2a367087a0255 CHECK ((bedroom_definition IN('unsegmented','unreported') AND bedrooms_min IS NULL AND bedrooms_max IS NULL) OR (bedroom_definition='exact' AND bedrooms_min>=0 AND bedrooms_min=bedrooms_max) OR (bedroom_definition='range' AND bedrooms_min>=0 AND bedrooms_max>=bedrooms_min) OR (bedroom_definition='open_ended' AND bedrooms_min>=0 AND bedrooms_max IS NULL));
ALTER TABLE market_data_instrument DROP CONSTRAINT ns_french_identity_type;
"""

class Migration(migrations.Migration):
    dependencies = [('market_data', '0009_alter_acquisitionevent_receipt_metadata_and_more'), ('customer', '0003_alter_productquote_contract_terms_and_more'), ('simulation', '0003_alter_comparison_compatibility_summary_and_more')]
    operations = [migrations.RunSQL(SQL, REVERSE_SQL)]
