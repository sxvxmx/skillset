---
name: notify
description: Send requested Telegram notifications and job completion or progress alerts using a configured Cloudflare Worker.
---

# Notify

Send only notifications requested by the user. Creating or editing the skill does not authorize a live test message. Never include secrets or sensitive transcripts in notifications.

## First setup

If `config/notifications.env` is absent, guide the user through [setup](references/setup.md). Run `python3 scripts/setup.py` from this skill directory in an interactive terminal; the user enters the Worker URL and API key there, not in chat. Do not deploy a Worker or send a live message unless requested. The configuration is local to this skill and must never be included in a distributed copy. Python 3.10+ and curl are required.

## Send

Global flags precede the subcommand. Use the actual skill path:

```bash
python3 /path/to/notify/scripts/notify.py send --content 'The requested job completed.'
python3 /path/to/notify/scripts/notify.py --source 'Agent / host' send --file /path/to/message.txt
```

Use `send --dry-run` to validate and print the payload without credentials or network access. Set `NOTIFY_ENV_FILE` or pass `--env-file` before the subcommand to use an alternative configuration, such as on a remote execution host. Do not expose credentials in command arguments, output, or messages.

## Watch a job

Use an existing notifier when suitable; do not attach duplicate notifiers. Run the watcher on the job host in a detached process with a log and known PID. Copy the helper and securely provision a separate config on that host if necessary.

```bash
python3 /path/to/notify/scripts/notify.py watch /run/status.json --title 'Model experiment'
```

The status must be atomically written JSON with `state` and a stable `run_id` or `started_at`; otherwise pass `--run-id`. Terminal states are `completed`, `failed`, `cancelled`, `canceled`, `aborted` and `aborted_*`. Never infer completion from a vanished process. Include `completed` and `total`, optional `model`, `finished_at`, `wall_seconds`, `results_path` and verified `notification_metrics`. If requested, add `--milestones 20 40 60 80`; progress comes from top-level counts or `percent`. Record real wall time, including setup and cleanup. Release resources and persist terminal status before sending the final alert.

The watcher defaults to a 24-hour limit; change it with `--max-wait` in seconds. It saves pending events and records confirmed deliveries in a ledger next to the status file. On delivery failure, repair the issue and rerun the same watcher. Give restarted jobs a new run identity. Retries are bounded and delivery errors do not change the job outcome. Lost acknowledgments can cause duplicate messages; the endpoint does not guarantee idempotency.
