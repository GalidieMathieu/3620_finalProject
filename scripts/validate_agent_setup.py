"""Validate Northstar's reviewed Codex subset, not runtime client discovery.

Python 3.11+ supplies TOML; PyYAML supplies real YAML parsing (requirements-dev.txt).
No shell, database, provider fetch or source-data traversal is performed.
"""
from __future__ import annotations

import argparse
import re
import sys
import tomllib
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml

ROOT = Path(__file__).resolve().parents[1]
SKILLS = frozenset('''northstar-ui-design-system builder-ui-integration northstar-ui-review
frontend-architecture frontend-accessibility react-performance frontend-api-integration
django-api-security authorization-privacy security-review architecture-review
database-migration-safety market-data-integrity financial-math-review
test-driven-development code-review production-readiness'''.split())
AGENTS = frozenset(['architect', 'frontend-reviewer', 'security-reviewer', 'finance-reviewer', 'qa-reviewer'])
AI_DOCS = ['README', 'INITIAL_AUDIT', 'ARCHITECTURE_RULES', 'SECURITY_MODEL', 'CODE_QUALITY',
           'REVIEW_PROCESS', 'RELEASE_CHECKLIST', 'REFERENCE_SOURCES', 'VALIDATION', 'TOKEN_OPTIMIZATION']
DESIGN_DOCS = ['DESIGN_SYSTEM', 'DESIGN_TOKENS', 'COMPONENT_CATALOG', 'BUILDER_IMPORT_GUIDE', 'UI_REVIEW_CHECKLIST']
GUIDANCE = ['AGENTS.md', 'frontend/AGENTS.md', 'backend/AGENTS.md',
            'backend/apps/simulation/AGENTS.md', 'backend/apps/market_data/AGENTS.md', 'data_pipeline/AGENTS.md']


class UniqueLoader(yaml.SafeLoader):
    """Reject duplicate keys instead of silently accepting the last value."""


def unique_mapping(loader, node, deep=False):
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if not isinstance(key, str) or key in result:
            raise ValueError('YAML keys must be unique strings')
        result[key] = loader.construct_object(value_node, deep=deep)
    return result


UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)


def skill_metadata(text: str, *, northstar: bool = True) -> tuple[dict, str]:
    match = re.match(r'\A---\r?\n(.*?)\r?\n---\r?\n(.*)\Z', text, re.S)
    if not match:
        raise ValueError('missing or malformed YAML frontmatter')
    metadata = yaml.load(match[1], Loader=UniqueLoader)
    if not isinstance(metadata, dict) or not {'name', 'description'} <= set(metadata):
        raise ValueError('skill requires name and description frontmatter')
    if northstar and set(metadata) != {'name', 'description'}:
        raise ValueError('Northstar-authored skills use name and description only')
    name, description = metadata['name'], metadata['description']
    if not isinstance(name, str) or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', name) or len(name) > 64:
        raise ValueError('invalid skill name')
    if not isinstance(description, str) or not 30 <= len(description) <= 1024 or len(description.split()) < 6:
        raise ValueError('description must explain a concrete activation and purpose')
    return metadata, match[2]


def config_errors(config: dict) -> list[str]:
    errors = []
    if set(config) != {'approval_policy', 'sandbox_mode', 'agents'}:
        errors.append('project config has missing or unreviewed keys (including model overrides)')
    if config.get('approval_policy') != 'on-request' or config.get('sandbox_mode') != 'workspace-write':
        errors.append('project must retain on-request/workspace-write defaults')
    agents = config.get('agents', {})
    if not isinstance(agents, dict) or set(agents) != {'max_concurrent_threads_per_session'}:
        errors.append('unreviewed agents configuration')
    elif type(agents['max_concurrent_threads_per_session']) is not int or not 1 <= agents['max_concurrent_threads_per_session'] <= 2:
        errors.append('subagent concurrency must be an integer from 1 to 2')
    return errors


def agent_errors(agent: dict, expected: str) -> list[str]:
    errors = []
    if set(agent) != {'name', 'description', 'developer_instructions', 'features'}:
        errors.append('missing/unreviewed custom-agent keys; permissions/models belong to parent')
    if agent.get('name') != expected:
        errors.append('agent name must match its filename')
    for key in ['description', 'developer_instructions']:
        if not isinstance(agent.get(key), str) or len(agent[key].strip()) < 30:
            errors.append(f'{key} is missing or uninformative')
    instructions = agent.get('developer_instructions', '')
    if isinstance(instructions, str) and ('Do not edit' not in instructions or 'read-only' not in instructions):
        errors.append('reviewer needs explicit no-edit and read-only limitations')
    expected_features = {'apps': False, 'plugins': False, 'memories': False, 'request_permissions_tool': False}
    if agent.get('features') != expected_features:
        errors.append('reviewer capability restrictions differ from reviewed subset')
    return errors


def reference_errors(path: Path, text: str, root: Path) -> list[str]:
    errors = []
    # Markdown inline destinations, including optional angle-bracket paths.
    for target in re.findall(r'\]\(([^)]+)\)', text):
        target = target.strip().strip('<>')
        parsed = urlsplit(target)
        if parsed.scheme or target.startswith('#'):
            continue
        destination = (path.parent / unquote(parsed.path)).resolve()
        if not destination.is_relative_to(root.resolve()) or not destination.exists():
            errors.append(f'unresolved/outside internal reference: {target}')
    return errors


def validate(root: Path) -> list[str]:
    errors = []
    docs = [root / p for p in GUIDANCE]
    docs += [root / f'docs/ai/{name}.md' for name in AI_DOCS]
    docs += [root / f'docs/architecture/frontend/design-system/{name}.md' for name in DESIGN_DOCS]
    docs += [root / 'docs/ai/decisions/0001-engineering-framework.md']
    skill_paths = sorted((root / '.agents/skills').glob('*/SKILL.md'))
    if not SKILLS <= {p.parent.name for p in skill_paths}:
        errors.append('required Northstar skill inventory is incomplete')
    # Nested discovery roots would create ambiguous duplicates; only authored source trees.
    for directory in ['frontend', 'backend', 'data_pipeline', '.codex']:
        if (root / directory / '.agents/skills').exists():
            errors.append(f'duplicate skill discovery root: {directory}/.agents/skills')
    seen = set()
    for path in skill_paths:
        try:
            northstar = path.parent.name in SKILLS
            metadata, body = skill_metadata(path.read_text(encoding='utf-8'), northstar=northstar)
            name = metadata['name']
            if name in seen or name != path.parent.name:
                errors.append(f'{path}: duplicate or mismatched skill name')
            seen.add(name)
            for heading in ['Purpose and activation', 'Scope and non-goals', 'Required context and references',
                            'Procedure', 'Verification', 'Expected output']:
                if northstar and f'## {heading}' not in body:
                    errors.append(f'{path}: missing {heading}')
        except (ValueError, yaml.YAMLError, OSError) as exc:
            errors.append(f'{path}: {exc}')
    docs += [path for path in skill_paths if path.parent.name in SKILLS]
    for path in docs:
        if not path.is_file():
            errors.append(f'missing required document: {path.relative_to(root)}')
            continue
        text = path.read_text(encoding='utf-8')
        if re.search(r'\b(TODO|TBD|FIXME|PLACEHOLDER)\b|\[INSERT\b', text):
            errors.append(f'{path}: unfinished scaffold marker')
        errors.extend(f'{path.relative_to(root)}: {error}' for error in reference_errors(path, text, root))
    agent_paths = sorted((root / '.codex/agents').glob('*.toml'))
    if {p.stem for p in agent_paths} != AGENTS:
        errors.append('required reviewer inventory differs')
    for path in [root / '.codex/config.toml', *agent_paths]:
        try:
            config = tomllib.loads(path.read_text(encoding='utf-8'))
            found = config_errors(config) if path.name == 'config.toml' else agent_errors(config, path.stem)
            errors.extend(f'{path.relative_to(root)}: {error}' for error in found)
        except (OSError, ValueError) as exc:
            errors.append(f'{path}: {exc}')
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    args = parser.parse_args()
    errors = validate(args.root.resolve())
    for error in errors:
        print(f'FAIL: {error}')
    if errors:
        return 1
    print(f'PASS: {len(SKILLS)} skills, {len(AGENTS)} agents, configuration and references.')
    print('NOT VERIFIED by this script: actual Codex discovery, sandbox enforcement or VS Code UI.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
