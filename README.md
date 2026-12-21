# Hesaketvmese

Code like you're creating something new.

**Code like Mark is watching.**

“Mark” is [Mark III Gate](https://github.com/CimTS/Mark-III-Gate), our open-source independent patch verifier. **Hesaketvmesē trains the builder; Mark judges the result.** Hesaketvmesē guides the agent before and during implementation. Mark independently checks patch scope, behavioral red-first evidence, the full test gate, and optional mutation testing in an isolated scratch clone. A locally green patch is not the same as a Mark approval.

Hesaketvmesē is an evidence-first programming skill built around adversarial test-driven development: define the contract, try to break it, prove the tests can detect defects, and earn a green result without bypassing independent review.

The workflow emphasizes isolated witnesses, exact boundaries, state preservation, mutation resistance, bounded cleanup, narrow changes, and reproducible verification.

## Agent skill

- [SKILL.md](SKILL.md) — the canonical skill instructions.
- [agents/openai.yaml](agents/openai.yaml) — optional agent-facing interface metadata.

## Installation

Hesaketvmesē uses the open [Agent Skills](https://agentskills.io/) format. It is not tied to a particular model, provider, programming language, IDE, or operating system. The skill itself contains instructions only and requires no runtime dependencies.

### Option 1 — Multi-agent installer

With Node.js and npm installed, run the [Skills CLI](https://github.com/vercel-labs/skills) from your project's root:

```sh
npx skills add CimTS/Hesaketvmese --skill hesaketvmese-programming-skill
```

Choose whichever agents you use when prompted. The installer supports Claude Code, Codex, Gemini CLI, Cursor, Grok, GitHub Copilot, OpenCode, Cline, and many other coding-agent hosts.

To make the skill available across your projects instead of just one repository, add `-g`:

```sh
npx skills add CimTS/Hesaketvmese --skill hesaketvmese-programming-skill -g
```

Use `npx skills list` (or `npx skills list -g` for a global installation) to inspect installed skills. Consult the [installer's documentation](https://github.com/vercel-labs/skills/blob/main/docs/commands.md) for targeting additional agents, updates, and removal.

### Option 2 — Manual installation (no package manager required)

Download [SKILL.md](https://github.com/CimTS/Hesaketvmese/blob/main/SKILL.md) using GitHub's **Raw** or download option. Save it in a folder named `hesaketvmese-programming-skill` inside your agent's skill directory.

| Agent | Project skills directory | Personal skills directory |
| --- | --- | --- |
| Claude Code | `.claude/skills/` | `~/.claude/skills/` |
| Codex | `.agents/skills/` | `~/.agents/skills/` |
| Gemini CLI | `.gemini/skills/` | `~/.gemini/skills/` |
| Cursor / Grok Build | `.cursor/skills/` | `~/.cursor/skills/` |
| GitHub Copilot | `.github/skills/` | `~/.copilot/skills/` |
| OpenCode | `.opencode/skills/` | `~/.config/opencode/skills/` |
| Other compatible agents | Consult your agent's skills documentation | Consult your agent's skills documentation |

Many clients also recognize the shared `.agents/skills/` project directory. Use the paths supported by your specific client and version.

For example, using a shell on Linux, macOS, or Windows with Git Bash, from a project that supports the shared directory:

```sh
mkdir -p .agents/skills/hesaketvmese-programming-skill
curl -fL https://raw.githubusercontent.com/CimTS/Hesaketvmese/main/SKILL.md \
  -o .agents/skills/hesaketvmese-programming-skill/SKILL.md
```

On Windows using PowerShell:

```powershell
$skillDir = ".agents/skills/hesaketvmese-programming-skill"
New-Item -ItemType Directory -Force -Path $skillDir | Out-Null
Invoke-WebRequest -Uri "https://raw.githubusercontent.com/CimTS/Hesaketvmese/main/SKILL.md" -OutFile "$skillDir/SKILL.md"
```

Substitute the appropriate directory from the table if your agent uses a different location. The optional `agents/openai.yaml` metadata is not required for the skill's portable instructions.

### Option 3 — Any other agent, chat assistant, or local model

Native skill support is not a prerequisite. Download or copy the contents of [SKILL.md](SKILL.md), then:

- For a hosted assistant with custom skill imports, import the skill using its supported UI and package format.
- For an assistant or IDE with project instructions, add the skill to the project context or have the assistant read the local file before coding.
- For a self-hosted model or custom agent framework, include the instruction body in its system/developer prompt or task context.
- For an ordinary chat assistant, attach or paste the file and ask it to follow the skill for your coding task.

These fallback methods do not require a specific vendor. The agent must still have the tools, permissions, and ability to execute its verification steps; reading the skill alone does not constitute verification.

## Usage

After installation, confirm that your agent discovers the skill using its skills list or management UI. Activate the skill explicitly by name if supported, or ask:

> Apply the Hesaketvmesē Programming Skill to this task. Code like Mark is watching: design behavioral tests before implementation, try to break the patch, and return the verification evidence.

Use it before implementing and again before handoff. In clients with explicit invocation, use the host's syntax (for example, `/hesaketvmese-programming-skill` in Claude Code or `$hesaketvmese-programming-skill` in Codex).

Use it alongside the repository's tests and independent gate. For independent patch verification, install [Mark III Gate](https://github.com/CimTS/Mark-III-Gate) separately and follow its instructions.
