# skillset

A collection of reusable agent skills. Each folder is a self-contained skill that can be installed in an agent's skills directory or loaded by pointing the agent at its `SKILL.md`.

## Skills

| Skill | Purpose |
| --- | --- |
| [notify](notify/) | Send requested Telegram notifications and job completion/progress alerts through your own Cloudflare Worker. |
| [technical-presentations](technical-presentations/) | Plan, create, and review technical presentations with a clear argument, audience-appropriate visuals, and verified deliverables. |

### notify

Sends only notifications explicitly requested by the user — never secrets or sensitive transcripts. It supports one-off messages and watching a job's status file to report progress and terminal states, with confirmed-delivery tracking and bounded retries.

- Instructions: [notify/SKILL.md](notify/SKILL.md)
- First-time setup (Telegram bot, Worker deployment, client config): [notify/references/setup.md](notify/references/setup.md)
- Requires Python 3.10+, `curl`, and a Cloudflare account for the Worker. The `watch` helper uses `fcntl` (macOS/Linux).
- The distribution contains no credentials. The client key is stored locally in the installed skill's private `config/` folder, which must never be shared.

### technical-presentations

Guides the whole presentation workflow: clarifying the brief, drafting the narrative, producing accurate figures, building the deck, and verifying the result. It bundles a shared "house kit" of templates, fonts, and authoring/checking tools for technical decks.

- Instructions: [technical-presentations/SKILL.md](technical-presentations/SKILL.md)
- Briefing questions: [technical-presentations/questions.md](technical-presentations/questions.md)
- References: [narrative review](technical-presentations/references/brief-and-narrative.md), [visual review](technical-presentations/references/visual-review.md), [house toolkit](technical-presentations/references/house-toolkit.md)
- The bundled toolkit requires Python 3.11+, `uv`, and the dependencies in its `pyproject.toml`/`uv.lock`. Default outputs are PPTX, a static PDF, and a separate speaker-script PDF.

## Installation

Install the desired skill folder into the skills location used by your agent, then reload skills or start a new session if your agent requires it. For agents without skill discovery, provide the path to the skill's `SKILL.md` and its accompanying folder as context. Exact installation and reload steps vary by agent.

## License

[MIT](LICENSE) © 2026 sxvxmx
