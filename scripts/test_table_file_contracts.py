"""Focused regression tests for the versioned compatibility repair."""
import json
from io import BytesIO
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from apps.market_data.table_files.contracts import amendment, classify_instrument, require_import_space, import_limits, raw_copy_batches
from audit_database_foundation import release_readiness


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.delta = amendment(Path(__file__).resolve().parents[1])

    def instrument(self, asset='equity_us', namespace='french_research_universe', flag='False'):
        return {'asset_class': asset, 'namespace': namespace,
                'definition': json.dumps({'tradable_source_flag': flag})}

    def test_french_universe_preserves_asset_class_and_is_not_a_fund(self):
        row = self.instrument()
        actual = classify_instrument(row, self.delta)
        self.assertEqual(actual['identity_kind'], 'research_universe')
        self.assertIs(actual['source_tradable'], False)
        self.assertEqual(actual['usage_restriction'], 'research_only')
        self.assertEqual(row['asset_class'], 'equity_us')

    def test_all_four_literal_classifications_are_supported(self):
        for asset in ('listed_real_estate', 'listed_real_estate', 'equity_us', 'equity_developed_ex_us'):
            self.assertEqual(classify_instrument(self.instrument(asset), self.delta)['usage_restriction'], 'research_only')

    def test_source_fund_reference_is_not_forward_return_approval(self):
        actual = classify_instrument(self.instrument('bond', 'vendor_us_symbol', 'True'), self.delta)
        self.assertEqual(actual['identity_kind'], 'tradable_instrument_reference')
        self.assertEqual(actual['usage_restriction'], 'research_only')

    def test_cannot_promote_research_universe_to_tradable(self):
        with self.assertRaises(ValueError):
            classify_instrument(self.instrument(flag='True'), self.delta)

    def test_unknown_classification_is_rejected(self):
        with self.assertRaises(ValueError):
            classify_instrument(self.instrument('imagined_asset'), self.delta)

    def test_unknown_tradability_stays_null(self):
        actual = classify_instrument(self.instrument('bond', 'unknown', None), self.delta)
        self.assertIsNone(actual['source_tradable'])
        self.assertEqual(actual['identity_kind'], 'unspecified')

    def test_each_payload_has_distinct_required_role(self):
        for kind, role in self.delta['payload_roles'].items():
            releases = [{'id': 'r', 'dataset_id': 'd'}]
            datasets = [{'id': 'd', 'payload_kind': kind}]
            artifacts = [{'id': 'm', 'kind': 'manifest'}, {'id': 'p', 'kind': 'prepared'}]
            links = [{'release_id': 'r', 'artifact_id': 'm', 'role': 'manifest'},
                     {'release_id': 'r', 'artifact_id': 'p', 'role': role}]
            self.assertEqual(release_readiness(releases, links, artifacts, datasets, self.delta['payload_roles']), [])
            links[1]['role'] = 'source_input'
            self.assertEqual(len(release_readiness(releases, links, artifacts, datasets, self.delta['payload_roles'])), 1)

    def test_full_drive_is_rejected_before_bulk_loading(self):
        with patch.dict('os.environ',{'NORTHSTAR_MIN_FREE_GIB':'20'}), patch('shutil.disk_usage',return_value=SimpleNamespace(free=0)):
            with self.assertRaisesRegex(ValueError,'Insufficient free storage'):require_import_space(Path('.'))

    def test_sufficient_drive_capacity_is_accepted(self):
        with patch.dict('os.environ',{'NORTHSTAR_MIN_FREE_GIB':'20'}), patch('shutil.disk_usage',return_value=SimpleNamespace(free=30*1024**3)):
            require_import_space(Path('.'))

    def test_null_token_matches_actual_sealed_contract(self):
        from apps.market_data.table_files.attestation import NULL
        root=Path(__file__).resolve().parents[1]
        manifest=json.loads((root/'data/sql_ready/v1/manifest.json').read_text())
        self.assertEqual(NULL,manifest['csv']['null'])
        self.assertEqual([ord(c) for c in NULL],[92,78])

    def test_docker_volume_capacity_is_checked_separately(self):
        with patch.dict('os.environ', {'NORTHSTAR_MIN_FREE_GIB':'40', 'NORTHSTAR_STORAGE_PATHS':'volume'}), patch('shutil.disk_usage', side_effect=[SimpleNamespace(free=50*1024**3), SimpleNamespace(free=1024**3)]):
            with self.assertRaisesRegex(ValueError, 'at volume'):
                require_import_space(Path('.'))

    def test_runtime_reserve_and_batch_settings_are_bounded(self):
        with patch.dict('os.environ', {'NORTHSTAR_RUNTIME_FREE_GIB':'8', 'NORTHSTAR_STORAGE_PATHS':''}), patch('shutil.disk_usage', return_value=SimpleNamespace(free=7*1024**3)):
            with self.assertRaises(ValueError):
                require_import_space(Path('.'), runtime=True)
        with patch.dict('os.environ', {'NORTHSTAR_IMPORT_BATCH_ROWS':'5000', 'NORTHSTAR_IMPORT_WORK_MEM_MB':'8'}):
            self.assertEqual(import_limits(), (5000, 8))
        for key, value in [('NORTHSTAR_IMPORT_BATCH_ROWS','1000000'), ('NORTHSTAR_IMPORT_WORK_MEM_MB','256')]:
            with patch.dict('os.environ', {key:value}):
                with self.assertRaises(ValueError):
                    import_limits()

    def test_copy_batches_preserve_quoted_newlines_quotes_and_null_tokens(self):
        original = b'id,value\n1,"first\nsecond"\n2,"a ""quote"""\n3,\\N\n4,"\\N"\n'
        chunks = list(raw_copy_batches(BytesIO(original), 1))
        self.assertEqual([count for _, count in chunks], [1, 1, 1, 1])
        self.assertEqual(original, b'id,value\n' + b''.join(block.split(b'\n', 1)[1] for block, _ in chunks))
        self.assertIn(b'3,\\N\n', chunks[2][0])
        self.assertIn(b'4,"\\N"\n', chunks[3][0])

    def test_copy_batches_enforce_byte_budget_at_record_boundaries(self):
        chunks = list(raw_copy_batches(BytesIO(b'id,value\n1,abcdef\n2,ghijkl\n'), 20000, max_bytes=12))
        self.assertEqual([count for _, count in chunks], [1, 1])
        with self.assertRaisesRegex(ValueError, 'Unterminated'):
            list(raw_copy_batches(BytesIO(b'id,value\n1,"unfinished\n'), 1))


if __name__ == '__main__':
    unittest.main()
