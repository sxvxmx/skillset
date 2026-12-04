# Setup

Install the `notify` folder in the skills directory used by your agent, and reload skills or start a new session if your agent requires it. For an agent without automatic skill discovery, provide the path to `SKILL.md` and the complete folder as context, or use the helper directly. Python 3.10+ and curl are needed on each sending host. The helper uses `fcntl` and is intended for macOS or Linux.

## Create a Telegram bot

1. In Telegram, message [@BotFather](https://t.me/BotFather), create a bot and keep its token private. Send your new bot a message such as `/start`.
2. Obtain your numeric chat ID. One option is to open `https://api.telegram.org/bot<TOKEN>/getUpdates` privately and find the `message.chat.id` in the response. The URL contains your token; do not share it. This method requires that the bot has no active webhook. For groups, add the bot and send a message in the group. See the [Telegram Bot API](https://core.telegram.org/bots/api#getupdates).

## Deploy your Worker

A Cloudflare account, Node.js and npm are required. From the skill's `worker` directory:

```bash
npx wrangler login
npx wrangler deploy
npx wrangler secret put API_KEY
npx wrangler secret put TELEGRAM_BOT_TOKEN
npx wrangler secret put TELEGRAM_CHAT_ID
```

Choose a unique Worker `name` in `wrangler.jsonc` if needed. Create a long random API key, for example `python3 -c 'import secrets; print(secrets.token_urlsafe(32))'`, and retain it privately. Enter it at the first secret prompt, followed by your Telegram bot token and numeric chat ID at their respective prompts. The initial deployment returns a `workers.dev` URL; append `/messages` for the client. The initial Worker rejects requests until all three secrets are configured. Each secret update deploys a new version. See [Cloudflare's secret documentation](https://developers.cloudflare.com/workers/configuration/secrets/).

## Configure the client

From the skill directory run `python3 scripts/setup.py` interactively and enter the Worker URL including `/messages` and the same API key. The key is hidden while typing. The file `config/notifications.env` is created with owner-only permissions; keep the skill directory private, and never distribute this file. You can rerun setup to replace it. To use a client on another machine, provision the URL and key securely there as well.

After an explicit request to test delivery, run `python3 scripts/notify.py send --content 'Notify setup complete.'`. A successful response contains `ok` confirmation from the Worker; the helper prints its delivery result. If it fails, check the URL, matching API keys, bot token, chat ID, and that you started the bot. Failures are reported without printing credentials. `send --dry-run` checks only the payload, not the connection.
