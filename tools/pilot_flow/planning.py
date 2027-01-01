"""Plan routing for the existing thirteen-role workflow; no tool/model execution."""
import hashlib
import re

SCOPES = {
    'review': 'Review existing behavior without changing requirements.',
    'localized_fix': 'One understood, local defect; existing requirements and tests define success.',
    'new_feature': 'New user-visible behavior or workflow.',
    'cross_component': 'Changes span independently owned components or introduce a migration.',
    'sensitive_change': 'Changes to data, access, money, external service or API contract.',
    'uncertain': 'Requirements or effects are unclear, or success criteria need discovery.',
}
MODES = ('auto', 'spec-kit')
ARTIFACTS = ('spec.md', 'plan.md', 'tasks.md', 'analysis.md')
VERSION = '1.5.1'
SKILLS = ('speckit-specify', 'speckit-clarify', 'speckit-plan',
          'speckit-tasks', 'speckit-analyze')
SKILL_HASHES = dict(zip(SKILLS, (
    'a4e6d6369540cbb7ffe37b3205b04c919b7067178adc401f957e6b8267545684',
    'e24db8b08370f83257f16f4616fce63a6a0c335af75b3a4c79fc7f93352aef00',
    '9962dc3f7fddb8ed994e883220ca545e4bcb3eb139a38fa891fd5e52fc80ded3',
    '01db8c666236eb0be43167c298d07ab4c9869c713006a15e652a9aac4c3b82b2',
    '21afee3e0bdb2b35dc85dbdbfeb9359f9b2cf017ff03d0cc127732453a2f0d45',
)))
MAX_ARTIFACT_BYTES = 16000
MAX_CONTEXT_BYTES = 32000


def route(scope, mode='auto', review_only=False):
    if scope not in SCOPES or mode not in MODES:
        raise ValueError('invalid planning decision')
    if scope == 'review' and not review_only:
        raise ValueError('repair cannot be classified as review-only')
    return 'spec-kit' if mode == 'spec-kit' or scope not in ('review', 'localized_fix') else 'direct'


def verify_install(root):
    """Pin the five native instructions used for the planning handoff."""
    for name, expected in SKILL_HASHES.items():
        path = root / '.agents' / 'skills' / name / 'SKILL.md'
        if path.resolve() != path or not path.is_file() or path.stat().st_size > 100000:
            raise ValueError('missing or unsafe pinned Spec Kit skill: ' + name)
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError('pinned Spec Kit skill changed: ' + name)
    return dict(SKILL_HASHES)


def validate_artifacts(docs):
    """Check completeness/traceability, not the truth of an author's assertions."""
    if set(docs) != set(ARTIFACTS):
        raise ValueError('four Spec Kit artifacts required')
    sizes = [len(text.encode()) for text in docs.values()]
    if any(n == 0 or n > MAX_ARTIFACT_BYTES for n in sizes) or sum(sizes) > MAX_CONTEXT_BYTES:
        raise ValueError('invalid Spec Kit artifact size')
    if any(re.search(r'\[\s*NEEDS CLARIFICATION\b|\[\s*NEEDS INPUT\b', text, re.I)
           for text in docs.values()):
        raise ValueError('unresolved clarification')
    requirements = set(re.findall(r'\bFR-\d{3,}\b', docs['spec.md']))
    tasks = set(re.findall(r'\bT\d{3,}\b', docs['tasks.md']))
    if not requirements or not tasks:
        raise ValueError('missing requirement or task identifiers')
    if not re.search(r'(?im)^\s*Status:\s*READY\s*$', docs['analysis.md']) or not re.search(
            r'(?im)^\s*Unresolved critical/high:\s*0\s*$', docs['analysis.md']):
        raise ValueError('Spec Kit analysis has not cleared critical/high issues')
    # Explicit same-line requirement-to-task linkage from the analyzed plan.
    # This avoids counting unrelated mentions of a requirement as coverage.
    covered = set()
    for line in docs['analysis.md'].splitlines():
        linked = set(re.findall(r'\bT\d{3,}\b', line))
        if linked and linked <= tasks:
            covered.update(re.findall(r'\bFR-\d{3,}\b', line))
    if not requirements <= covered:
        raise ValueError('unmapped Spec Kit requirements')
    return sorted(requirements)
