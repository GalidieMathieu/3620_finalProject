import sys
import tempfile
import unittest
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from validate_agent_setup import agent_errors, config_errors, reference_errors, skill_metadata
from check_source_safety import scan_text


class AgentGuardTests(unittest.TestCase):
    def test_yaml_rejects_duplicate_keys_and_unsafe_tags(self):
        for front in ['name: demo\nname: other\ndescription: Valid description for a workflow with context',
                      'name: !!python/object/apply:os.system [echo]\ndescription: Valid description for a workflow with context']:
            with self.assertRaises((ValueError, yaml.YAMLError)):
                skill_metadata(f'---\n{front}\n---\nBody\n')

    def test_multiline_yaml_is_parsed_and_names_are_validated(self):
        metadata, _ = skill_metadata('---\nname: valid-skill\ndescription: >\n  Review the actual ownership boundary\n  when private financial endpoints change.\n---\nBody\n')
        self.assertEqual(metadata['name'], 'valid-skill')
        with self.assertRaises(ValueError):
            skill_metadata('---\nname: Bad--Skill\ndescription: Review ownership when private financial endpoints change.\n---\nBody\n')

    def test_permission_widening_and_unknown_keys_are_rejected(self):
        safe = {'approval_policy': 'on-request', 'sandbox_mode': 'workspace-write',
                'agents': {'max_concurrent_threads_per_session': 2}}
        self.assertEqual(config_errors(safe), [])
        self.assertTrue(config_errors({**safe, 'sandbox_mode': 'danger-full-access'}))
        self.assertTrue(config_errors({**safe, 'model': 'forced-model'}))
        self.assertTrue(config_errors({**safe, 'agents': {'max_threads_typo': 2}}))

    def test_agent_cannot_claim_its_own_permission_override(self):
        self.assertTrue(agent_errors({'name': 'reviewer', 'sandbox_mode': 'read-only'}, 'reviewer'))

    def test_references_reject_missing_and_outside_paths(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            doc = root / 'guide.md'
            (root / 'exists.md').touch()
            self.assertEqual(reference_errors(doc, '[ok](exists.md)', root), [])
            self.assertTrue(reference_errors(doc, '[bad](missing.md)', root))
            self.assertTrue(reference_errors(doc, '[bad](../outside.md)', root))

    def test_secret_patterns_without_printing_values(self):
        self.assertTrue(scan_text('gh' + 'p_' + 'a' * 36))
        self.assertTrue(scan_text('-----BEGIN ' + 'PRIVATE KEY-----\n' + 'a' * 64))
        self.assertFalse(scan_text("b'-----BEGIN " + "PRIVATE KEY-----' in content"))
        self.assertFalse(scan_text('read credentials from environment variables'))

    def test_external_skills_keep_valid_extra_metadata(self):
        metadata, _ = skill_metadata('---\nname: external-skill\ndescription: Review an externally maintained workflow for a specific task.\nmetadata:\n  author: external\n---\nBody\n', northstar=False)
        self.assertEqual(metadata['name'], 'external-skill')


if __name__ == '__main__':
    unittest.main()
