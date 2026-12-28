"""Actions storage/minutes guard (PR #46 findings).

Account Actions storage hit 100% of the Free 0.5 GB allowance
(2026-12-28). This repo's verify workflow uploads no artifacts, so
the blowout cannot come from here today; this guard keeps it that
way. The workflow is parsed as YAML and the settings are validated
at *both* scopes (workflow-level and job-level). Job-level
permissions replace workflow-level permissions wholesale, while
workflow-level and job-level concurrency controls both apply
independently (neither replaces the other) -- so validating only
one scope would let a bad block hide behind a good block at the
other scope:

- permissions, wherever declared, are exactly ``contents: read``,
  and every job's effective permissions are that too;
- every job has an integer ``timeout-minutes`` in 1..25;
- concurrency, wherever declared, has group exactly the whitelisted
  template below (a group embedding e.g. ``github.run_id`` is unique
  per run and would silently defeat cancellation) and cancels only
  superseded pull-request runs (never pushes to develop/main).
  The job-level group must differ from the workflow-level group:
  GitHub shares one concurrency namespace, so identical groups
  deadlock-cancel the job and verification never runs -- the job
  template is therefore ``verify-job-...``. Expression layouts are
  normalised before comparison: whitespace anywhere, either side
  of the event comparison, and redundant parentheses around it are
  equivalent; anything else (double-quoted expression strings,
  which GitHub rejects outright, ``!= 'push'``, boolean true/false,
  the string shorthand which cannot express PR-only cancellation)
  is rejected;
- every ``actions/upload-artifact`` step carries its own ``with``
  block with integer ``retention-days`` in 1..7 (a retention key on
  a neighbouring step does not count).

Negative/positive cases run against a controlled synthetic fixture
workflow, not mutations of the real file, so the guard's own tests
cannot silently rot when verify.yml changes shape. The real
workflow is then validated as-is.
"""
import copy
from pathlib import Path

import yaml

WF_PATH = Path('.github/workflows/verify.yml')
READ_ONLY = {'contents': 'read'}
# Exact whitelist (layout-normalised): PR runs group by PR number,
# pushes by ref. Anything else -- github.run_id, github.run_attempt,
# extra suffixes -- makes each run its own group so nothing is ever
# cancelled.
GROUP_TEMPLATE = \
    "verify-${{github.event.pull_request.number||github.ref}}"
# Job scope must use a distinct group (shared namespace: identical
# workflow/job groups deadlock-cancel the job, PR #46 minor).
JOB_GROUP_TEMPLATE = \
    "verify-job-${{github.event.pull_request.number||github.ref}}"
# PR-only cancellation, either comparison order.
CANCEL_PR_ONLY = {
    "${{github.event_name=='pull_request'}}",
    "${{'pull_request'==github.event_name}}",
}


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _normalise_expr(value):
    """Layout-insensitive form of a ${{ }} expression string."""
    if not isinstance(value, str):
        return None
    # No quote conversion: GitHub expression strings must use
    # single quotes; double quotes throw (PR #46 minor).
    expr = ''.join(value.split())
    if expr.startswith('${{') and expr.endswith('}}'):
        inner = expr[3:-2]
        # Strip redundant parentheses wrapping the whole comparison.
        while inner.startswith('(') and inner.endswith(')'):
            inner = inner[1:-1]
        expr = '${{' + inner + '}}'
    return expr


def _validate_concurrency(conc, label, template=GROUP_TEMPLATE):
    assert isinstance(conc, dict), \
        f'{label} concurrency must be a mapping with group and ' \
        'cancel-in-progress (string shorthand cannot express ' \
        'PR-only cancellation)'
    group = conc.get('group')
    assert isinstance(group, str) and \
        ''.join(group.split()) == template, \
        f'{label} concurrency group {group!r} must be exactly ' \
        'the whitelisted PR-number/ref template for its scope ' \
        '(no run_id etc.; job group must differ from workflow)'
    cancel = conc.get('cancel-in-progress')
    assert _normalise_expr(cancel) in CANCEL_PR_ONLY, \
        f'{label} cancel-in-progress {cancel!r} must cancel ' \
        'superseded PR runs only, never pushes'


def validate(wf):
    assert isinstance(wf, dict), 'workflow must be a YAML mapping'
    jobs = wf.get('jobs')
    assert isinstance(jobs, dict) and jobs, 'workflow jobs missing'
    # Both scopes: a declared block must be safe even if the other
    # scope currently overrides it.
    if 'permissions' in wf:
        assert wf['permissions'] == READ_ONLY, \
            f"workflow permissions {wf['permissions']!r} != contents: read"
    if 'concurrency' in wf:
        _validate_concurrency(wf['concurrency'], 'workflow')
    for name, job in jobs.items():
        assert isinstance(job, dict), f'job {name} must be a mapping'
        if 'permissions' in job:
            assert job['permissions'] == READ_ONLY, \
                f"job {name} permissions {job['permissions']!r} " \
                '!= contents: read'
        if 'concurrency' in job:
            _validate_concurrency(job['concurrency'], f'job {name}',
                                  JOB_GROUP_TEMPLATE)
            if 'concurrency' in wf and isinstance(
                    wf['concurrency'], dict) and isinstance(
                    job['concurrency'], dict):
                wf_group = wf['concurrency'].get('group')
                job_group = job['concurrency'].get('group')
                assert not (isinstance(wf_group, str) and
                            isinstance(job_group, str) and
                            ''.join(wf_group.split()) ==
                            ''.join(job_group.split())), \
                    f'job {name} concurrency group identical to ' \
                    'workflow group (shared namespace deadlock)'
        # Effective permissions (job replaces workflow wholesale);
        # concurrency: each declared scope validated above, and
        # every job must have an applicable control (its own or
        # the workflow-level one).
        perms = job.get('permissions', wf.get('permissions'))
        assert perms == READ_ONLY, \
            f'job {name} effective permissions {perms!r} != contents: read'
        timeout = job.get('timeout-minutes')
        assert _is_int(timeout) and 1 <= timeout <= 25, \
            f'job {name} timeout-minutes {timeout!r} not an int in 1..25'
        conc = job.get('concurrency', wf.get('concurrency'))
        assert conc is not None, \
            f'job {name} effective concurrency missing'
        # Each declared scope was validated above against its own
        # template; no separate effective check (the two scopes
        # apply independently, neither replaces the other).
        steps = job.get('steps')
        assert isinstance(steps, list) and steps, f'job {name} steps missing'
        for step in steps:
            assert isinstance(step, dict), f'job {name} step must be a mapping'
            uses = step.get('uses')
            if isinstance(uses, str) and \
                    uses.split('@')[0] == 'actions/upload-artifact':
                with_block = step.get('with')
                assert isinstance(with_block, dict), \
                    'upload-artifact step needs its own with block'
                retention = with_block.get('retention-days')
                assert _is_int(retention) and 1 <= retention <= 7, \
                    f'artifact retention-days {retention!r} not an int in 1..7'


# Controlled fixture: minimal compliant workflow. All guard
# self-tests mutate copies of this, never the real verify.yml.
FIXTURE = {
    'name': 'Verify playable builds',
    'on': ['push', 'pull_request'],
    'permissions': {'contents': 'read'},
    'concurrency': {
        'group': 'verify-${{ github.event.pull_request.number '
                 '|| github.ref }}',
        'cancel-in-progress':
            "${{ github.event_name == 'pull_request' }}",
    },
    'jobs': {
        'verify': {
            'runs-on': 'ubuntu-24.04',
            'timeout-minutes': 25,
            'steps': [
                {'uses': 'actions/checkout@v7'},
                {'run': 'bash scripts/check.sh'},
            ],
        },
    },
}
validate(copy.deepcopy(FIXTURE))


def fixture_job(w):
    return w['jobs']['verify']


def rejected(mutate, label):
    bad = copy.deepcopy(FIXTURE)
    mutate(bad)
    try:
        validate(bad)
    except AssertionError:
        return
    raise AssertionError(f'guard accepted mutation: {label}')


def accepted(mutate, label):
    ok = copy.deepcopy(FIXTURE)
    mutate(ok)
    try:
        validate(ok)
    except AssertionError as e:
        raise AssertionError(f'guard rejected valid layout {label}: {e}')


# Permissions: both scopes, masked or not.
rejected(lambda w: fixture_job(w).update(
    permissions={'contents': 'write'}), 'job permissions write override')
rejected(lambda w: w.update(permissions='write-all'),
         'workflow permissions write-all')
rejected(lambda w: (w.update(permissions={'contents': 'write'}),
                    fixture_job(w).update(
                        permissions={'contents': 'read'})),
         'bad workflow permissions masked by good job override')
rejected(lambda w: w.pop('permissions'), 'no permissions anywhere')
accepted(lambda w: fixture_job(w).update(
    permissions={'contents': 'read'}), 'job permissions read override')

rejected(lambda w: fixture_job(w).pop('timeout-minutes'),
         'timeout missing')
rejected(lambda w: fixture_job(w).update(**{'timeout-minutes': 26}),
         'timeout over cap')
rejected(lambda w: fixture_job(w).update(**{'timeout-minutes': '25'}),
         'timeout as string')

# Concurrency cancellation: both scopes, masked or not, and the
# event comparison must be exactly PR-only.
GOOD_CONC = {
    'group': 'verify-${{ github.event.pull_request.number '
             '|| github.ref }}',
    'cancel-in-progress': "${{ github.event_name == 'pull_request' }}",
}
JOB_CONC = {
    'group': 'verify-job-${{ github.event.pull_request.number '
             '|| github.ref }}',
    'cancel-in-progress': "${{ github.event_name == 'pull_request' }}",
}
for cancel in (True, False,
               "${{ github.event_name != 'push' }}",
               "${{ github.event_name == 'push' }}",
               "${{ github.ref == 'refs/heads/develop' }}",
               'pull_request'):
    rejected(lambda w, cancel=cancel: w['concurrency'].update(
        **{'cancel-in-progress': cancel}),
        f'workflow cancel-in-progress {cancel!r}')
    rejected(lambda w, cancel=cancel: fixture_job(w).update(
        concurrency={**JOB_CONC, 'cancel-in-progress': cancel}),
        f'job cancel-in-progress {cancel!r}')
rejected(lambda w: (w['concurrency'].update(
                        **{'cancel-in-progress': True}),
                    fixture_job(w).update(concurrency=dict(JOB_CONC))),
         'bad workflow concurrency masked by good job override')
rejected(lambda w: w.pop('concurrency'), 'no concurrency anywhere')
rejected(lambda w: w.update(concurrency=GOOD_CONC['group']),
         'workflow concurrency string shorthand')
rejected(lambda w: fixture_job(w).update(
    concurrency=GOOD_CONC['group']),
    'job concurrency string shorthand')
# Equivalent layouts of the same PR-only comparison are accepted at
# either scope: comparison order, parentheses, spacing. Double
# quotes are NOT equivalent: GitHub expression strings must use
# single quotes, so double-quoted forms are rejected below.
for cancel in ("${{ 'pull_request' == github.event_name }}",
               "${{ ( github.event_name == 'pull_request' ) }}",
               "${{\n  github.event_name\t==\n  'pull_request'\n}}"):
    accepted(lambda w, cancel=cancel: w['concurrency'].update(
        **{'cancel-in-progress': cancel}),
        f'workflow cancel layout {cancel!r}')
    accepted(lambda w, cancel=cancel: fixture_job(w).update(
        concurrency={**JOB_CONC, 'cancel-in-progress': cancel}),
        f'job cancel layout {cancel!r}')
accepted(lambda w: fixture_job(w).update(concurrency=dict(JOB_CONC)),
         'job concurrency override, distinct group, both scopes valid')
# Identical workflow/job groups deadlock-cancel the job (shared
# namespace): the workflow template at job scope is rejected.
rejected(lambda w: fixture_job(w).update(concurrency=dict(GOOD_CONC)),
         'job concurrency group identical to workflow group')
# Double-quoted expression strings throw in GitHub: rejected at
# both scopes.
for cancel in ('${{github.event_name=="pull_request"}}',
               '${{ ( github.event_name == "pull_request" ) }}'):
    rejected(lambda w, cancel=cancel: w['concurrency'].update(
        **{'cancel-in-progress': cancel}),
        f'workflow double-quoted cancel {cancel!r}')
    rejected(lambda w, cancel=cancel: fixture_job(w).update(
        concurrency={**JOB_CONC, 'cancel-in-progress': cancel}),
        f'job double-quoted cancel {cancel!r}')
accepted(lambda w: w['concurrency'].update(
    group='verify-${{\n github.event.pull_request.number\n'
          '|| github.ref }}'),
    'group layout whitespace')

# Whitelist: per-run uniqueness defeats cancellation even when the
# PR-number/ref substrings are present, at either scope, masked or not.
for group in (
        'verify-${{ github.run_id }}',
        'verify-${{ github.event.pull_request.number || github.ref }}'
        '-${{ github.run_id }}',
        'verify-${{ github.event.pull_request.number || github.ref }}'
        '-${{ github.run_attempt }}',
        'verify-${{ github.ref || github.event.pull_request.number }}',
        'verify-${{ github.event.pull_request.number }}',
        'other-${{ github.event.pull_request.number || github.ref }}'):
    rejected(lambda w, group=group: w['concurrency'].update(group=group),
             f'workflow concurrency group not whitelisted: {group}')
    rejected(lambda w, group=group: fixture_job(w).update(
        concurrency={**JOB_CONC, 'group': group}),
        f'job concurrency group not whitelisted: {group}')
    rejected(lambda w, group=group: (
        w['concurrency'].update(group=group),
        fixture_job(w).update(concurrency=dict(JOB_CONC))),
        f'bad workflow group masked by good job override: {group}')

for retention in (None, 0, 8, '7', True):
    def add_upload(w, retention=retention):
        step = {'uses': 'actions/upload-artifact@v4'}
        if retention is not None:
            step['with'] = {'retention-days': retention}
        fixture_job(w)['steps'].append(step)
    rejected(add_upload, f'upload retention {retention!r}')
# Retention on the *next* step must not satisfy an upload step.
rejected(lambda w: fixture_job(w)['steps'].extend([
    {'uses': 'actions/upload-artifact@v4'},
    {'run': 'true', 'with': {'retention-days': 3}}]),
    'retention borrowed from neighbouring step')
# A compliant upload step is accepted (guard is not a blanket ban).
accepted(lambda w: fixture_job(w)['steps'].append(
    {'uses': 'actions/upload-artifact@v4',
     'with': {'retention-days': 7}}), 'compliant upload step')

# The real workflow, as-is.
wf = yaml.safe_load(WF_PATH.read_text(encoding='utf-8'))
validate(wf)
uploads = sum(
    1 for job in wf['jobs'].values() for step in job['steps']
    if isinstance(step.get('uses'), str)
    and step['uses'].split('@')[0] == 'actions/upload-artifact')

print(f'actions_guard OK (upload-artifact steps: {uploads})')
