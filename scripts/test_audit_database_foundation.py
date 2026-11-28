"""Regression checks for the Stage 1 lifecycle acceptance gate; no database."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from audit_database_foundation import inspect_diagrams, release_readiness


class ReleaseReadinessTests(unittest.TestCase):
    def setUp(self):
        self.datasets = [{'id': 'd', 'payload_kind': 'numerical'}]
        self.releases = [{'id': 'r', 'dataset_id': 'd'}]
        self.artifacts = [{'id': 'm', 'kind': 'manifest'}, {'id': 'p', 'kind': 'prepared'}]
        self.links = [
            {'release_id': 'r', 'artifact_id': 'm', 'role': 'manifest'},
            {'release_id': 'r', 'artifact_id': 'p', 'role': 'prepared_observations'},
        ]

    def check(self, links=None, artifacts=None):
        return release_readiness(self.releases, self.links if links is None else links,
                                 self.artifacts if artifacts is None else artifacts, self.datasets)

    def test_source_and_qa_links_do_not_finalize_release(self):
        self.assertEqual(self.check(links=[])[0]['missing'],
                         [['manifest', 'manifest'], ['prepared_observations', 'prepared']])

    def test_correct_roles_and_kinds_satisfy_existing_guard(self):
        self.assertEqual(self.check(), [])

    def test_wrong_kind_is_not_accepted_based_on_role_alone(self):
        self.artifacts[0]['kind'] = 'raw_source'
        self.assertEqual(self.check()[0]['missing'], [['manifest', 'manifest']])

    def test_another_release_cannot_supply_missing_artifacts(self):
        self.links[0]['release_id'] = 'other'
        self.assertEqual(self.check()[0]['missing'], [['manifest', 'manifest']])

    def test_spatial_release_does_not_use_numerical_guard(self):
        self.datasets[0]['payload_kind'] = 'spatial'
        self.assertEqual(self.check(links=[]), [])

    def test_unknown_artifact_does_not_satisfy_guard(self):
        self.links[0]['artifact_id'] = 'unknown'
        self.assertEqual(self.check()[0]['missing'], [['manifest', 'manifest']])


class DiagramConsistencyTests(unittest.TestCase):
    def test_optional_parent_cardinality_uses_mermaid_left_hand_notation(self):
        tables = {
            'parent': {'columns': [{'name': 'id', 'type': 'bigint', 'pk': True, 'fk': None}]},
            'child': {'columns': [
                {'name': 'id', 'type': 'bigint', 'pk': True, 'fk': None},
                {'name': 'parent_id', 'type': 'bigint', 'pk': False, 'nullable': True,
                 'fk': {'table': 'parent', 'column': 'id'}},
            ]},
        }
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            output = root / 'docs/architecture/postgre/view.md'
            output.parent.mkdir(parents=True)
            diagram = ('```mermaid\nerDiagram\n parent {\n bigint id PK\n }\n'
                       ' child {\n bigint id PK\n bigint parent_id FK\n }\n'
                       ' parent o|..o{ child : parent_id\n```\n')
            output.write_text(diagram)
            self.assertEqual(inspect_diagrams(root, tables)['errors'], [])
            output.write_text(diagram.replace('o|..o{', '||..o{'))
            self.assertTrue(any('nullable cardinality mismatch' in error
                                for error in inspect_diagrams(root, tables)['errors']))


if __name__ == '__main__':
    unittest.main()
