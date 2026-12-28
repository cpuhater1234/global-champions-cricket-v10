"""Actions storage/minutes guard (PR #46 findings).

Account Actions storage hit 100% of the Free 0.5 GB allowance
(2026-12-28). This repo's verify workflow uploads no artifacts, so
the blowout cannot come from here today; this guard keeps it that
way. The workflow is parsed as YAML and the *effective* settings
are validated (job-level permissions/concurrency replace the
workflow-level ones in GitHub Actions, so a regex over the raw text
could be bypassed by a job override):

- effective permissions per job are exactly ``contents: read``;
- every job has an integer ``timeout-minutes`` in 1..25;
- effective concurrency group is exactly the whitelisted template
  below (a group embedding e.g. ``github.run_id`` is unique per run
  and would silently defeat cancellation) and cancels only
  superseded pull-request runs (never pushes to develop/main);
- every ``actions/upload-artifact`` step carries its own ``with``
  block with integer ``retention-days`` in 1..7 (a retention key on
  a neighbouring step does not count).

Negative mutations of the parsed workflow are asserted to fail, so
the guard itself cannot silently rot.
"""
import copy
from pathlib import Path

import yaml

WF_PATH = Path('.github/workflows/verify.yml')
READ_ONLY = {'contents': 'read'}
CANCEL_PR_ONLY = "${{github.event_name=='pull_request'}}"
# Exact whitelist (whitespace-insensitive): PR runs group by PR
# number, pushes by ref. Anything else -- github.run_id,
# github.run_attempt, extra suffixes -- makes each run its own
# group so nothing is ever cancelled.
GROUP_TEMPLATE = \
    "verify-${{github.event.pull_request.number||github.ref}}"


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def validate(wf):
    assert isinstance(wf, dict), 'workflow must be a YAML mapping'
    jobs = wf.get('jobs')
    assert isinstance(jobs, dict) and jobs, 'workflow jobs missing'
    for name, job in jobs.items():
        assert isinstance(job, dict), f'job {name} must be a mapping'
        # Job permissions replace workflow permissions wholesale.
        perms = job.get('permissions', wf.get('permissions'))
        assert perms == READ_ONLY, \
            f'job {name} effective permissions {perms!r} != contents: read'
        timeout = job.get('timeout-minutes')
        assert _is_int(timeout) and 1 <= timeout <= 25, \
            f'job {name} timeout-minutes {timeout!r} not an int in 1..25'
        # Job concurrency likewise replaces the workflow-level block.
        conc = job.get('concurrency', wf.get('concurrency'))
        assert isinstance(conc, dict), \
            f'job {name} effective concurrency missing'
        group = conc.get('group')
        assert isinstance(group, str) and \
            ''.join(group.split()) == GROUP_TEMPLATE, \
            f'job {name} concurrency group {group!r} must be exactly ' \
            'the whitelisted PR-number/ref template (no run_id etc.)'
        cancel = conc.get('cancel-in-progress')
        assert isinstance(cancel, str) and \
            ''.join(cancel.split()) == CANCEL_PR_ONLY, \
            f'job {name} cancel-in-progress {cancel!r} must cancel ' \
            'superseded PR runs only, never pushes'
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


wf = yaml.safe_load(WF_PATH.read_text(encoding='utf-8'))
validate(wf)
uploads = sum(
    1 for job in wf['jobs'].values() for step in job['steps']
    if isinstance(step.get('uses'), str)
    and step['uses'].split('@')[0] == 'actions/upload-artifact')

# Negative mutations: each must be rejected by validate().
def rejected(mutate, label):
    bad = copy.deepcopy(wf)
    mutate(bad)
    try:
        validate(bad)
    except AssertionError:
        return
    raise AssertionError(f'guard accepted mutation: {label}')


def first_job(w):
    return next(iter(w['jobs'].values()))


rejected(lambda w: first_job(w).update(
    permissions={'contents': 'write'}), 'job permissions write override')
rejected(lambda w: w.update(permissions='write-all'),
         'workflow permissions write-all')
rejected(lambda w: first_job(w).pop('timeout-minutes'), 'timeout missing')
rejected(lambda w: first_job(w).update(**{'timeout-minutes': 26}),
         'timeout over cap')
rejected(lambda w: first_job(w).update(**{'timeout-minutes': '25'}),
         'timeout as string')
rejected(lambda w: w['concurrency'].update(
    **{'cancel-in-progress': True}), 'cancel pushes too')
rejected(lambda w: w['concurrency'].update(
    **{'cancel-in-progress': False}), 'never cancel superseded PRs')
rejected(lambda w: first_job(w).update(concurrency={
    'group': 'verify-${{ github.ref }}', 'cancel-in-progress': True}),
    'job concurrency override cancelling pushes')
# Whitelist: per-run uniqueness defeats cancellation even when the
# PR-number/ref substrings are present.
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
             f'concurrency group not whitelisted: {group}')
    rejected(lambda w, group=group: first_job(w).update(concurrency={
        'group': group,
        'cancel-in-progress': "${{ github.event_name == 'pull_request' }}"}),
        f'job concurrency group not whitelisted: {group}')
for retention in (None, 0, 8, '7', True):
    def add_upload(w, retention=retention):
        step = {'uses': 'actions/upload-artifact@v4'}
        if retention is not None:
            step['with'] = {'retention-days': retention}
        first_job(w)['steps'].append(step)
    rejected(add_upload, f'upload retention {retention!r}')
# Retention on the *next* step must not satisfy an upload step.
rejected(lambda w: first_job(w)['steps'].extend([
    {'uses': 'actions/upload-artifact@v4'},
    {'run': 'true', 'with': {'retention-days': 3}}]),
    'retention borrowed from neighbouring step')
# A compliant upload step is accepted (guard is not a blanket ban).
ok = copy.deepcopy(wf)
first_job(ok)['steps'].append(
    {'uses': 'actions/upload-artifact@v4', 'with': {'retention-days': 7}})
validate(ok)

print(f'actions_guard OK (upload-artifact steps: {uploads})')
