# skillset

A collection of reusable agent skills. Each folder is a self-contained skill that can be installed in an agent's skills directory or loaded by pointing the agent at its `SKILL.md`.

## Skills

| Skill | Purpose |
| --- | --- |
| [notify](notify/) | Send requested Telegram notifications and job completion/progress alerts through your own Cloudflare Worker. |
| [technical-presentations](technical-presentations/) | Plan, create, and review technical presentations with a clear argument, audience-appropriate visuals, and verified deliverables. |

## Installation

Install the desired skill folder into the skills location used by your agent, then reload skills or start a new session if your agent requires it. For agents without skill discovery, provide the path to the skill's `SKILL.md` and its accompanying folder as context. Exact installation and reload steps vary by agent.

## License

[MIT](LICENSE) © 2026 sxvxmx
