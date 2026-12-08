#!/usr/bin/env python3
"""Local-only RunningHub artwork client. Submission is explicit and never retried."""
import argparse
import json
import os
import re
import sys
import fcntl
import hashlib
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, HTTPRedirectHandler, build_opener, urlopen

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT / '.local-art'
CONFIG = Path(os.environ.get('RUNNINGHUB_CONFIG', '/Users/jinfanzhej/game/sailing-mall/.local-art/runninghub.env'))
MODELS = {
    'text-to-image': '/openapi/v2/dola-Seedream-5.5/text-to-image',
    'image-to-image': '/openapi/v2/dola-Seedream-5.5/image-to-image',
}
QUERY = '/openapi/v2/query'
ALLOWED_FIELDS = {'prompt', 'width', 'height', 'resolution', 'outputFormat',
                  'watermark', 'background', 'optimizePromptMode', 'safetyIdentifier', 'imageUrls'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def configuration(require_key=False):
    values = {}
    if CONFIG.exists():
        require(CONFIG.stat().st_mode & 0o077 == 0, 'Config must have permissions 600.')
        for line in CONFIG.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            key, separator, value = line.partition('=')
            if separator:
                values[key.strip()] = value.strip().strip('\"\'')
    key = os.environ.get('RUNNINGHUB_API_KEY') or values.get('RUNNINGHUB_API_KEY', '')
    base = (os.environ.get('RUNNINGHUB_BASE_URL') or values.get('RUNNINGHUB_BASE_URL',
            'https://www.runninghub.ai')).rstrip('/')
    require(base == 'https://www.runninghub.ai', 'This setup is for the selected runninghub.ai account.')
    require('\n' not in key and '\r' not in key, 'Invalid API key format.')
    if require_key:
        require(bool(key), f'Fill RUNNINGHUB_API_KEY in {CONFIG}; do not paste it in chat.')
    return base, key


def specification(path):
    spec = json.loads(Path(path).read_text())
    mode, body = spec.get('mode'), spec.get('body')
    require(mode in MODELS and isinstance(body, dict), 'Expected mode and JSON body.')
    require(not (set(body) - ALLOWED_FIELDS), 'Unexpected request fields.')
    require(isinstance(body.get('prompt'), str) and len(body['prompt']) >= 5, 'Prompt is too short.')
    require(body.get('resolution') == '1K' and 'width' not in body and 'height' not in body,
            'Project cost policy: new images require resolution=1K, with no custom width/height. Historical requests cannot be resubmitted.')
    if 'resolution' in body:
        require(body['resolution'] in ('1K', '1.5K', '2K'), 'Invalid resolution.')
        require('width' not in body and 'height' not in body,
                'Use resolution OR width/height; resolution overrides custom dimensions.')
    elif 'width' in body or 'height' in body:
        w, h = body.get('width'), body.get('height')
        require(type(w) is int and type(h) is int and 240 <= w <= 11520 and 240 <= h <= 11520,
                'Width and height must be integers from 240 to 11520.')
        require(921600 <= w*h <= 8294400 and 1/16 <= w/h <= 16, 'Unsupported image area or ratio.')
    require(body.get('outputFormat', 'png') in ('png', 'jpeg'), 'Invalid outputFormat.')
    require(body.get('background', 'auto') in ('auto', 'transparent', 'opaque'), 'Invalid background.')
    require(not (body.get('outputFormat') == 'jpeg' and body.get('background') == 'transparent'),
            'Transparent output requires PNG.')
    require(body.get('watermark', 'false') in ('false', 'true'), 'watermark uses documented string values.')
    require(body.get('optimizePromptMode', 'standard') == 'standard', 'Only standard is supported.')
    if 'safetyIdentifier' in body:
        require(isinstance(body['safetyIdentifier'], str) and len(body['safetyIdentifier']) <= 64,
                'Invalid safetyIdentifier.')
    if mode == 'image-to-image':
        refs = body.get('imageUrls')
        require(isinstance(refs, list) and 1 <= len(refs) <= 10, 'Provide 1 to 10 reference URLs.')
        for url in refs:
            require(isinstance(url, str) and urlparse(url).scheme == 'https' and bool(urlparse(url).hostname),
                    'Reference images must use HTTPS URLs accessible to RunningHub.')
    else:
        require('imageUrls' not in body, 'Use image-to-image when supplying references.')
    return mode, body


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def api(base, key, endpoint, body):
    request = Request(base + endpoint, data=json.dumps(body).encode(), method='POST', headers={
        'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json',
        'User-Agent': 'TribeObserver-ConceptArt/0.1',
    })
    # No automatic retry and no authenticated redirect to another origin.
    try:
        with build_opener(NoRedirect()).open(request, timeout=45) as response:
            value = json.loads(response.read())
    except HTTPError as error:
        raise RuntimeError(f'RunningHub HTTP {error.code}; request was not retried.') from None
    except (URLError, TimeoutError, json.JSONDecodeError) as error:
        raise RuntimeError(f'{type(error).__name__}; outcome may be unknown. No retry was made.') from None
    require(isinstance(value, dict), 'Unexpected response; inspect the original task before resubmitting.')
    # Remove any accidental credential echo before persisting the response.
    return json.loads(json.dumps(value).replace(key, '[REDACTED]')) if key else value


def job_path(name):
    require(re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}', name), 'Use a simple job name.')
    return PRIVATE / 'jobs' / name


def save(path, value):
    temporary = path.with_suffix('.tmp')
    with temporary.open('w') as handle:
        os.chmod(temporary, 0o600)
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write('\n')
    temporary.replace(path)


def overview(value):
    return {k: value[k] for k in ('taskId', 'status', 'errorCode', 'usage') if k in value}


def is_balance_rejection(result):
    # Narrowly recognize the explicit response we received. Ambiguous submissions
    # (including error codes accompanied by a task ID) must stay blocked.
    return (not result.get('taskId') and not result.get('status')
            and str(result.get('errorCode')) == '605'
            and result.get('errorMessage') == 'Your balance is insufficient. Please top up your account.'
            and result.get('results') is None)


def reconcile_rejection(name):
    with generation_guard():
        path = job_path(name) / 'job.json'
        record = json.loads(path.read_text())
        require(not record.get('taskId') and record.get('state') in ('', 'UNKNOWN', 'SUBMITTING'),
                'Only an unresolved submission without a task ID can be reconciled.')
        require(is_balance_rejection(record.get('response', {})),
                'No explicit balance rejection; inspect provider history. Do not resubmit.')
        record['state'] = 'FAILED'
        record['reconciliation'] = {
            'at': datetime.now(timezone.utc).isoformat(),
            'basis': 'Preserved provider response explicitly rejected submission: 605 insufficient balance; no task ID. No inferred timeout outcome.'}
        save(path, record)
        print(json.dumps({'job': name, 'state': 'FAILED', 'responsePreserved': True}))


@contextmanager
def generation_guard():
    PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (PRIVATE / 'generation.lock').open('a') as lock:
        os.chmod(lock.name, 0o600)
        try:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError('Another generation operation owns the single slot; do not queue submissions.') from None
        try:
            yield
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)


def generation_slot(replaces=None):
    blocked = []
    for path in sorted((PRIVATE / 'jobs').glob('*/job.json')):
        record = json.loads(path.read_text())
        require(record.get('state') in ('SUCCESS', 'FAILED'),
                f'{path.parent.name} is unfinished or unknown. Resolve that original task first.')
        if not record.get('supersededBy') and record.get('review', {}).get('verdict') != 'accepted':
            blocked.append((path, record))
    if replaces:
        require(len(blocked) == 1 and blocked[0][0].parent.name == replaces,
                'A revision must replace the one outstanding rejected resource.')
        require(blocked[0][1].get('review', {}).get('verdict') == 'rejected',
                'Review and reject the current output before revising it.')
        return blocked[0]
    require(not blocked, 'Review the current resource before generating the next: ' +
            ', '.join(path.parent.name for path, _ in blocked))
    return None


def submit(path, name, confirmed, replaces=None):
    with generation_guard():
        prior = generation_slot(replaces)
        _submit(path, name, confirmed, prior)


def _submit(path, name, confirmed, prior):
    require(confirmed, 'Submission requires --confirm-one-image after the user approves one paid image.')
    mode, body = specification(path)
    base, key = configuration(require_key=True)
    directory = job_path(name)
    directory.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        directory.mkdir(mode=0o700)
    except FileExistsError:
        raise ValueError('This job already has a submission attempt. Use status, never resubmit it.') from None
    record = {'startedAt': datetime.now(timezone.utc).isoformat(), 'base': base,
              'endpoint': MODELS[mode], 'body': body, 'state': 'SUBMITTING'}
    if prior:
        record['replaces'] = prior[0].parent.name
    save(directory / 'job.json', record)
    if prior:
        prior[1]['supersededBy'] = name
        save(prior[0], prior[1])
    try:
        result = api(base, key, MODELS[mode], body)
    except Exception as error:
        record['state'] = 'UNKNOWN'
        record['note'] = str(error)
        save(directory / 'job.json', record)
        raise
    record.update(state='FAILED' if is_balance_rejection(result) else (result.get('status') or 'UNKNOWN'),
                  taskId=result.get('taskId'), response=result)
    save(directory / 'job.json', record)
    print(json.dumps(overview(result), ensure_ascii=False))
    require(not is_balance_rejection(result), 'Submission rejected: insufficient balance. No task created; no retry made.')
    require(bool(record.get('taskId')), 'No taskId returned. Inspect RunningHub history before another submission.')


def review(name, verdict, purpose, notes, evidence):
    with generation_guard():
        directory = job_path(name)
        record = json.loads((directory / 'job.json').read_text())
        require(record.get('state') in ('SUCCESS', 'FAILED'), 'A running or unknown task cannot be reviewed as complete.')
        require(len(purpose.strip()) >= 8 and len(notes.strip()) >= 20, 'Record the intended use and actual inspection findings.')
        require(verdict != 'accepted' or record['state'] == 'SUCCESS', 'A failed task is not a usable resource.')
        path = Path(evidence).resolve()
        require(path.is_file() and ROOT.resolve() in path.parents, 'Evidence must be an existing project file.')
        if verdict == 'accepted':
            require(any(directory.glob('output-*')), 'Download the generated output before accepting it.')
        record['review'] = {'verdict': verdict, 'purpose': purpose, 'notes': notes,
            'evidence': str(path.relative_to(ROOT)), 'evidenceSha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'reviewedAt': datetime.now(timezone.utc).isoformat()}
        save(directory / 'job.json', record)
        print(json.dumps({'job': name, 'review': record['review']}, ensure_ascii=False))


def status(name):
    directory = job_path(name)
    record = json.loads((directory / 'job.json').read_text())
    require(bool(record.get('taskId')), 'No saved taskId. Inspect provider history; do not resubmit.')
    base, key = configuration(require_key=True)
    require(record['base'] == base, 'Job belongs to another provider origin.')
    result = api(base, key, QUERY, {'taskId': record['taskId']})
    require(str(result.get('taskId')) == str(record['taskId']), 'Task query returned a different task.')
    record.update(state=result.get('status', 'UNKNOWN'), response=result)
    save(directory / 'job.json', record)
    print(json.dumps(overview(result), ensure_ascii=False))


def download(name):
    directory = job_path(name)
    record = json.loads((directory / 'job.json').read_text())
    result = record.get('response', {})
    require(result.get('status') == 'SUCCESS', 'Query the original task until it succeeds before downloading.')
    results = result.get('results')
    require(isinstance(results, list) and len(results) == 1, 'Expected exactly one image result; inspect task output.')
    for index, asset in enumerate(results):
        url = asset.get('url', '')
        require(urlparse(url).scheme == 'https', 'Output must be an HTTPS URL.')
        # Image downloads use no API credentials.
        with urlopen(Request(url, headers={'User-Agent': 'TribeObserver-ConceptArt/0.1'}), timeout=60) as response:
            data = response.read(50 * 1024 * 1024 + 1)
        require(len(data) <= 50 * 1024 * 1024, 'Image exceeds the download limit.')
        extension = 'png' if data.startswith(b'\x89PNG\r\n\x1a\n') else 'jpg' if data.startswith(b'\xff\xd8\xff') else None
        require(extension is not None, 'Output is not a PNG/JPEG image.')
        target = directory / f'output-{index+1}.{extension}'
        if target.exists():
            require(target.read_bytes() == data, 'Existing image differs; refusing to replace it.')
        else:
            target.write_bytes(data)
            os.chmod(target, 0o600)
        print(str(target))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    check = sub.add_parser('check', help='Validate a request locally; no API call.')
    check.add_argument('spec')
    send = sub.add_parser('submit', help='Submit one explicitly approved image once.')
    send.add_argument('spec')
    send.add_argument('--job', required=True)
    send.add_argument('--confirm-one-image', action='store_true')
    send.add_argument('--replaces', help='Revise the single rejected resource; do not advance to a different resource.')
    inspect = sub.add_parser('review', help='Record actual inspection evidence; success alone never releases the generation slot.')
    inspect.add_argument('--job', required=True)
    inspect.add_argument('--verdict', choices=['accepted', 'rejected'], required=True)
    inspect.add_argument('--purpose', required=True)
    inspect.add_argument('--notes', required=True)
    inspect.add_argument('--evidence', required=True)
    for verb in ('status', 'download', 'reconcile-rejection'):
        item = sub.add_parser(verb)
        item.add_argument('--job', required=True)
    args = parser.parse_args()
    if args.command == 'check':
        mode, body = specification(args.spec)
        base, key = configuration()
        print(json.dumps({'valid': True, 'url': base + MODELS[mode], 'body': body,
                          'keyConfigured': bool(key), 'networkRequests': 0}, ensure_ascii=False, indent=2))
    elif args.command == 'submit':
        submit(args.spec, args.job, args.confirm_one_image, args.replaces)
    elif args.command == 'status':
        status(args.job)
    elif args.command == 'download':
        download(args.job)
    elif args.command == 'reconcile-rejection':
        reconcile_rejection(args.job)
    else:
        review(args.job, args.verdict, args.purpose, args.notes, args.evidence)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, RuntimeError, OSError) as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
