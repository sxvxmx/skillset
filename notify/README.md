# Notify

A reusable agent skill for sending requested Telegram messages and job alerts through your own Cloudflare Worker. It can also be used directly from the command line.

Install the `notify` folder in the skills location used by your agent, or give the agent the path to [SKILL.md](SKILL.md) and ask it to follow those instructions. For agents without skill discovery, provide the file and its accompanying folder as context. Installation and reload steps vary by agent. See [the setup guide](references/setup.md) for deployment and first-time configuration.

The distribution contains no credentials. First-time setup stores the client key in the installed skill's private `config` folder. Never share that folder after setup.
