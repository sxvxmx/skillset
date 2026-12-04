#!/usr/bin/env python3
"""Explicit messages and durable completion-only alerts; Python 3.10+."""
import argparse
from datetime import datetime, timezone
import fcntl
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.parse import urlsplit

DEFAULT_ENV = Path(__file__).resolve().parent.parent / 'config' / 'notifications.env'


class DeliveryError(RuntimeError):
    pass


def config(path):
    values = {}
    for line in path.read_text().splitlines():
        line = line.strip().removeprefix('export ')
        key, sep, value = line.partition('=')
        if not sep or key.lstrip().startswith('#'):
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
            value = value[1:-1]
        values[key.strip()] = value
    key = values.get('NOTIFY_API_KEY') or values.get('X-API-Key')
    if not key or any(c in key for c in '\r\n'):
        raise ValueError('Missing or invalid notification API key')
    url = values.get('NOTIFY_URL', '')
    parsed = urlsplit(url)
    local = parsed.hostname == 'localhost'
    try:
        local = local or ipaddress.ip_address(parsed.hostname or '').is_loopback
    except ValueError:
        pass
    if not parsed.hostname or parsed.username or parsed.password or not (
        parsed.scheme == 'https' or parsed.scheme == 'http' and local
    ):
        raise ValueError('Use HTTPS (HTTP allowed only for loopback tests)')
    return url, key


def validate_payload(payload):
    for name, limit in [('content', 3800), ('source', 128)]:
        text = payload.get(name)
        if not isinstance(text, str) or not text.strip() or len(text.encode('utf-16-le')) // 2 > limit:
            raise ValueError(f'Invalid {name}; limit {limit} UTF-16 units')


def send(url, key, payload):
    validate_payload(payload)
    data = json.dumps(payload, ensure_ascii=False)
    # This worker rejects Python urllib's client fingerprint (Cloudflare 1010).
    # Use the established curl transport; credentials are supplied on stdin.
    command = ['curl', '--silent', '--show-error', '--noproxy', '*',
               '--connect-timeout', '5', '--max-time', '20', '--request', 'POST',
               '--header', '@-', '--data-binary', data, '--write-out', '\n%{http_code}', url]
    for attempt in range(4):
        delay, status = min(2 ** attempt, 30), None
        try:
            result = subprocess.run(command, input=f'X-API-Key: {key}\nContent-Type: application/json\n',
                                    capture_output=True, text=True, timeout=25)
            body_text, _, code = result.stdout.rpartition('\n')
            status = int(code) if code.strip().isdigit() else None
            try: body = json.loads(body_text)
            except ValueError: body = {}
            if result.returncode == 0 and status is not None and 200 <= status < 300 and isinstance(body, dict) and body.get('ok') is True:
                return {'http_status': status, 'message_id': body.get('message_id')}
            if status is not None and status not in (408, 429) and not 200 <= status < 300 and status < 500:
                raise DeliveryError(f'Notification rejected (HTTP {status})') from None
            if isinstance(body, dict) and body.get('retry_after'):
                delay = min(60, max(delay, float(body['retry_after'])))
        except (TimeoutError, OSError, ValueError, subprocess.TimeoutExpired):
            pass
        if attempt == 3:
            raise DeliveryError(f'Delivery unconfirmed after 4 attempts (HTTP {status or "unknown"})')
        time.sleep(delay)


def atomic(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + f'.{os.getpid()}.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    temp.replace(path)


def timestamp(text):
    dt = datetime.fromisoformat(str(text).replace('Z', '+00:00'))
    return dt.replace(tzinfo=timezone.utc).timestamp() if dt.tzinfo is None else dt.timestamp()


def wall_seconds(status):
    if status.get('wall_seconds') is not None:
        return max(0, float(status['wall_seconds']))
    if status.get('started_at'):
        end = timestamp(status['finished_at']) if status.get('finished_at') else time.time()
        return max(0, end - timestamp(status['started_at']))
    if status.get('elapsed_seconds') is not None:
        return max(0, float(status['elapsed_seconds']))
    return None


def terminal(state):
    return state in ('completed', 'failed', 'cancelled', 'canceled', 'aborted') or state.startswith('aborted_')


def counts(status):
    return (status.get('completed', status.get('completed_examples')),
            status.get('total', status.get('target_calls', status.get('target_examples'))))


def percent(status):
    if status.get('percent') is not None:
        return float(status['percent'])
    done, total = counts(status)
    return 100 * float(done) / float(total) if done is not None and total else None


def message(path, status, title, milestone=None):
    lines = [title or status.get('name') or path.parent.name,
             f'State: {status.get("state", "unknown")}']
    if status.get('model'):
        lines.append(f'Model: {status["model"]}')
    done, total = counts(status)
    if done is not None and total is not None:
        lines.append(f'Completed: {done}/{total}')
    if milestone is not None:
        lines.append(f'Progress milestone: {milestone:g}%')
    elapsed = wall_seconds(status)
    if elapsed is not None:
        hours, seconds = divmod(round(elapsed), 3600)
        minutes, seconds = divmod(seconds, 60)
        lines.append(f'Wall time: {hours}h {minutes}m {seconds}s')
    for key, value in status.get('notification_metrics', {}).items():
        lines.append(f'{key}: {value}')
    lines.append('Results: ' + str(status.get('results_path') or path.parent))
    return '\n'.join(lines)


def watch(args, url, key):
    path = args.status.resolve()
    ledger_path = args.ledger or path.with_name('notification_ledger.json')
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    with ledger_path.with_suffix('.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        ledger = json.loads(ledger_path.read_text()) if ledger_path.exists() else {'events': {}}
        deadline = time.monotonic() + args.max_wait
        while time.monotonic() < deadline:
            try:
                status = json.loads(path.read_text())
            except (OSError, ValueError):
                time.sleep(args.interval)
                continue
            identity = str(args.run_id or status.get('run_id') or status.get('started_at') or status.get('pid') or path)
            prefix = hashlib.sha256(identity.encode()).hexdigest()[:24]
            state = str(status.get('state', 'unknown'))
            done, progress = terminal(state), percent(status)
            events = [('terminal:' + state, None)] if done else [
                (f'progress:{n:g}', n) for n in args.milestones if progress is not None and progress >= n]
            for name, milestone in events:
                event_id = prefix + ':' + name
                if ledger['events'].get(event_id, {}).get('delivered'):
                    continue
                event = ledger['events'].setdefault(event_id, {'payload': {
                    'source': args.source, 'content': message(path, status, args.title, milestone)},
                    'delivered': False, 'run_identity': identity})
                atomic(ledger_path, ledger)
                delivery = send(url, key, event['payload'])
                event.update(delivered=True, delivery=delivery,
                             delivered_at=datetime.now(timezone.utc).isoformat())
                atomic(ledger_path, ledger)
                print(f'Notification delivered: {name}', flush=True)
            if done:
                return
            time.sleep(args.interval)
        raise TimeoutError('Watcher deadline reached; job outcome was not inferred')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--env-file', type=Path, default=Path(os.environ.get('NOTIFY_ENV_FILE', str(DEFAULT_ENV))))
    parser.add_argument('--source', default='Agent / ' + socket.gethostname())
    sub = parser.add_subparsers(dest='command', required=True)
    one = sub.add_parser('send')
    contents = one.add_mutually_exclusive_group(required=True)
    contents.add_argument('--content')
    contents.add_argument('--file', type=Path)
    one.add_argument('--dry-run', action='store_true')
    monitor = sub.add_parser('watch')
    monitor.add_argument('status', type=Path)
    monitor.add_argument('--title')
    monitor.add_argument('--run-id')
    monitor.add_argument('--ledger', type=Path)
    monitor.add_argument('--interval', type=float, default=15)
    monitor.add_argument('--max-wait', type=float, default=86400)
    monitor.add_argument('--milestones', nargs='*', type=float, default=[])
    args = parser.parse_args()
    try:
        if args.command == 'send':
            payload = {'content': args.file.read_text() if args.file else args.content, 'source': args.source}
            validate_payload(payload)
            if args.dry_run:
                print(json.dumps(payload, ensure_ascii=False))
                return 0
            url, key = config(args.env_file)
            print(json.dumps(send(url, key, payload)))
        else:
            if args.interval <= 0 or args.max_wait <= 0 or any(not 0 < n < 100 for n in args.milestones):
                parser.error('Positive intervals and milestones strictly between 0 and 100 required')
            args.milestones = sorted(set(args.milestones))
            url, key = config(args.env_file)
            watch(args, url, key)
    except (OSError, ValueError, DeliveryError, TimeoutError) as error:
        # Do not stringify transport exceptions, which may contain headers or URLs.
        print('Notification operation failed: ' + type(error).__name__, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
