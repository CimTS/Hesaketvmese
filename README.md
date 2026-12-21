# Hesaketvmesē

Code like you're creating something new.

**Code like Mark is watching.**

“Mark” is [Mark III Gate](https://github.com/CimTS/Mark-III-Gate), our open-source independent patch verifier. **Hesaketvmesē trains the builder; Mark judges the result.** Hesaketvmesē guides the agent before and during implementation. Mark independently checks patch scope, behavioral red-first evidence, the full test gate, and optional mutation testing in an isolated scratch clone. A locally green patch is not the same as a Mark approval.

Hesaketvmesē is an evidence-first programming skill built around adversarial test-driven development: define the contract, try to break it, prove the tests can detect defects, and earn a green result without bypassing independent review.

The workflow emphasizes isolated witnesses, exact boundaries, state preservation, mutation resistance, bounded cleanup, narrow changes, and reproducible verification.

## Agent skill

- [SKILL.md](skills/hesaketvmese-programming-skill/SKILL.md) — the canonical skill instructions.
- [agents/openai.yaml](skills/hesaketvmese-programming-skill/agents/openai.yaml) — optional agent-facing interface metadata.

The directory name `hesaketvmese-programming-skill` matches the `name` in `SKILL.md`. The Agent Skills specification requires that match. Keep `SKILL.md` in that directory; a copy at the repository root would hide it from the Skills CLI.

## Installation

Hesaketvmesē uses the open [Agent Skills](https://agentskills.io/) format. It is not tied to a particular model, provider, programming language, IDE, or operating system. The skill itself contains instructions only and requires no runtime dependencies.

### Option 1 — Multi-agent installer

With Node.js 22.20.0 or newer and npm installed, run the [Skills CLI](https://github.com/vercel-labs/skills) from your project's root:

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

Download [SKILL.md](https://github.com/CimTS/Hesaketvmese/blob/main/skills/hesaketvmese-programming-skill/SKILL.md) using GitHub's **Raw** or download option. Save it in a folder named `hesaketvmese-programming-skill` inside your agent's skill directory.

| Agent | Project skills directory | Personal skills directory |
| --- | --- | --- |
| Claude Code | `.claude/skills/` | `~/.claude/skills/` |
| Codex, Cursor, Gemini CLI, GitHub Copilot, Grok Build, OpenCode | `.agents/skills/` | `~/.agents/skills/` |
| Other compatible agents | Consult your agent's skills documentation | Consult your agent's skills documentation |

These are the directories the current Skills CLI writes. Older clients may still read a legacy location: Codex `.codex/skills/` and `~/.codex/skills/`, Gemini CLI `~/.gemini/skills/`, Cursor `~/.cursor/skills/`, Grok Build `.grok/skills/` and `~/.grok/skills/`, GitHub Copilot `.github/skills/` and `~/.copilot/skills/`, OpenCode `.opencode/skills/` and `~/.config/opencode/skills/`. Prefer the table unless your client version documents a different path.

The examples below install into a **new** project skill folder. They stop if that folder already exists, including when it links to a shared installation. For updates, use the original installer or review the new file alongside your local copy before replacing it.

Run this from the project root on Linux, macOS, or Windows with Git Bash.

```sh
(
  skills=.agents/skills
  dir="$skills/hesaketvmese-programming-skill"
  mkdir -p "$skills" && mkdir "$dir" || exit 1
  trap 'rm -f "$dir/download" && rmdir "$dir"' EXIT
  curl -qfsSL --max-time 60 https://raw.githubusercontent.com/CimTS/Hesaketvmese/main/skills/hesaketvmese-programming-skill/SKILL.md \
    -o "$dir/download" &&
    test -s "$dir/download" &&
    mv "$dir/download" "$dir/SKILL.md" &&
    trap - EXIT
)
```

Or use PowerShell from the project root.

```powershell
& {
    $ErrorActionPreference = "Stop"
    $dir = New-Item -ItemType Directory -Path ".agents/skills/hesaketvmese-programming-skill"
    $download = Join-Path $dir.FullName "download"
    try {
        Invoke-WebRequest -UseBasicParsing -TimeoutSec 60 -OutFile $download -Uri "https://raw.githubusercontent.com/CimTS/Hesaketvmese/main/skills/hesaketvmese-programming-skill/SKILL.md"
        if ((Get-Item -LiteralPath $download).Length -eq 0) { throw "Empty skill download" }
        Move-Item -LiteralPath $download -Destination (Join-Path $dir.FullName "SKILL.md")
    } catch {
        if (Test-Path -LiteralPath $download) { Remove-Item -LiteralPath $download }
        $dir.Delete()
        throw
    }
}
```

Substitute the appropriate directory from the table if your agent uses a different location. The optional [agents/openai.yaml](skills/hesaketvmese-programming-skill/agents/openai.yaml) metadata is not required for the skill's portable instructions.

### Option 3 — Any other agent, chat assistant, or local model

Native skill support is not a prerequisite. Download or copy the contents of [SKILL.md](skills/hesaketvmese-programming-skill/SKILL.md), then:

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

## Checks

From a checkout, with Python 3.9 or newer and no third-party packages:

```sh
python3 scripts/validate_repo.py
python3 -m unittest discover -s tests -q
```

To exercise the manual installation examples on Linux, run `python3 scripts/check_install.py -v` with `sh`, `curl` and PowerShell 7 (`pwsh`) available. On Windows, run `python scripts/check_install.py -v ManualInstall.test_powershell`. These checks execute the README commands in temporary projects with a loopback HTTP server, so run them only from a trusted checkout.
