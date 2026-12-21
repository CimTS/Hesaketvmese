#!/usr/bin/env python3
"""Validate this repository's skill, docs, license notice, hygiene, and CI.

The checker uses the Python standard library only. It refuses symlinks, keeps
every read inside the repository root, and caps each file read.
"""

from __future__ import annotations

import re
import subprocess
import sys
import unicodedata
from pathlib import Path

MAX_BYTES = 1_048_576
MAX_SKILL_NAME_LENGTH = 64
MAX_DESCRIPTION_LENGTH = 1024
MAX_COMPATIBILITY_LENGTH = 500
MAX_TIMEOUT_MINUTES = 30

EXPECTED_SKILL_DIR = Path("skills/hesaketvmese-programming-skill")
WORKFLOW_PATH = Path(".github/workflows/ci.yml")
RAW_SKILL_PREFIX = "https://raw.githubusercontent.com/CimTS/Hesaketvmese/main/"

ALLOWED_FRONTMATTER = {
    "name",
    "description",
    "license",
    "allowed-tools",
    "metadata",
    "compatibility",
}
SKIP_WALK_DIRS = {".git", "__pycache__", ".venv", "node_modules", ".pytest_cache"}

COPYRIGHT_PLACEHOLDER = "Copyright [yyyy] [name of copyright owner]"
COPYRIGHT_FILLED = re.compile(r"(?m)^[ \t]*Copyright[ \t]+(?:19|20)\d{2}[ \t]+\S+")
MARKDOWN_LINK = re.compile(r"\[[^\]]+\]\(([^)\s]+)\)")
ACTION_USE = re.compile(r"(?m)^[ \t]*(?:-[ \t]+)?uses:[ \t]*(\S+)")
# owner/name@<40 lowercase hex>. Mutable tags, branches, and short SHAs do not match.
PINNED_ACTION = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+@[0-9a-f]{40}\Z")

HYGIENE_PATTERNS = (
    (re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC |DSA )?PRIVATE KEY-----"), "private key"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "AWS access key id"),
    (re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b"), "GitHub token"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"), "GitHub fine-grained token"),
    (re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}"), "Slack token"),
    (
        re.compile(
            r"(?i)\b(?:api[_-]?key|secret|password|passwd|token)\b\s*[:=]\s*['\"][^'\"]{8,}['\"]"
        ),
        "credential assignment",
    ),
    (
        re.compile(
            r"(?<![\w.])(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}"
            r"|192\.168\.\d{1,3}\.\d{1,3}"
            r"|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})(?![\w.])"
        ),
        "private LAN address",
    ),
    (re.compile(r"(?:/home|/Users)/[A-Za-z0-9._-]+"), "personal home path"),
    (re.compile(r"\b[A-Za-z0-9-]+\.(?:internal|corp|local)\b"), "internal hostname"),
)

STALE_INSTALL_ROWS = (
    "| Cursor / Grok Build | `.cursor/skills/` |",
    "| Gemini CLI | `.gemini/skills/` |",
    "| GitHub Copilot | `.github/skills/` |",
    "| OpenCode | `.opencode/skills/` |",
)


class RepoCheckError(Exception):
    """A path or read failed a safety check."""


def default_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _within(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True


def contained_file(root: Path, candidate: Path) -> Path:
    """Resolve candidate inside root without following a symlink."""
    root_real = root.resolve(strict=True)
    if candidate.is_absolute():
        raw = candidate
    else:
        raw = root_real / candidate
    try:
        relative = raw.relative_to(root_real)
    except ValueError as exc:
        raise RepoCheckError("path escapes repository root") from exc
    if not relative.parts or any(part in {"..", ""} for part in relative.parts):
        raise RepoCheckError("path escapes repository root")

    current = root_real
    for part in relative.parts:
        if part == ".":
            continue
        current = current / part
        if current.is_symlink():
            raise RepoCheckError(f"refusing to follow symlink: {current}")
        if not current.exists():
            raise RepoCheckError(f"missing path: {current}")
    if not current.is_file():
        raise RepoCheckError(f"not a regular file: {current}")
    if not _within(current.resolve(strict=True), root_real):
        raise RepoCheckError("path escapes repository root")
    return current


def read_bounded(path: Path, root: Path, limit: int = MAX_BYTES) -> str:
    file_path = contained_file(root, path)
    with file_path.open("rb") as handle:
        blob = handle.read(limit + 1)
    if len(blob) > limit:
        raise RepoCheckError(f"file exceeds {limit} byte read limit: {file_path}")
    try:
        return blob.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise RepoCheckError(f"file is not UTF-8: {file_path}") from exc


def _field_value(raw: str) -> str:
    """Read the repository's single-line fields, keeping hashes inside quotes."""
    value = raw.strip()
    if value.startswith(("'", '"')):
        quoted = re.fullmatch(r"""("(?:[^"\\]|\\.)*"|'(?:[^']|'')*')(?:\s+#.*)?""", value)
        if not quoted:
            raise RepoCheckError("invalid quoted field")
        return quoted[1][1:-1]
    return re.split(r"(?:^|\s)#", value, maxsplit=1)[0].rstrip()


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].rstrip() != "---":
        raise RepoCheckError("SKILL.md must start with YAML frontmatter (---)")
    metadata: dict[str, str] = {}
    for line_number, line in enumerate(lines[1:], start=2):
        if line.rstrip() == "---":
            return metadata, "".join(lines[line_number:]).strip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[0] in {" ", "\t"}:
            raise RepoCheckError(
                f"SKILL.md frontmatter line {line_number} is nested; keep fields flat"
            )
        if ":" not in line:
            raise RepoCheckError(f"SKILL.md frontmatter line {line_number} is not a key")
        key, value = line.split(":", 1)
        key = key.strip()
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9-]*", key):
            raise RepoCheckError(f"SKILL.md frontmatter key is invalid: {key}")
        if key in metadata:
            raise RepoCheckError(f"SKILL.md frontmatter repeats key: {key}")
        metadata[key] = _field_value(value)
    raise RepoCheckError("SKILL.md frontmatter is not closed with ---")


def validate_skill_metadata(metadata: dict[str, str], skill_dir: Path) -> list[str]:
    errors: list[str] = []
    unexpected = sorted(set(metadata) - ALLOWED_FRONTMATTER)
    if unexpected:
        errors.append("unexpected frontmatter fields: " + ", ".join(unexpected))

    name = metadata.get("name", "")
    if "name" not in metadata:
        errors.append("missing required frontmatter field: name")
    else:
        errors.extend(_validate_name(name, skill_dir))

    description = metadata.get("description", "")
    if "description" not in metadata:
        errors.append("missing required frontmatter field: description")
    elif not description.strip():
        errors.append("description must be a non-empty string")
    elif len(description) > MAX_DESCRIPTION_LENGTH:
        errors.append(
            f"description exceeds {MAX_DESCRIPTION_LENGTH} characters ({len(description)})"
        )

    compatibility = metadata.get("compatibility")
    if compatibility is not None and len(compatibility) > MAX_COMPATIBILITY_LENGTH:
        errors.append(
            f"compatibility exceeds {MAX_COMPATIBILITY_LENGTH} characters "
            f"({len(compatibility)})"
        )
    return errors


def _validate_name(name: str, skill_dir: Path) -> list[str]:
    errors: list[str] = []
    if not name.strip():
        return ["name must be a non-empty string"]
    normalized = unicodedata.normalize("NFKC", name.strip())
    if len(normalized) > MAX_SKILL_NAME_LENGTH:
        errors.append(
            f"name exceeds {MAX_SKILL_NAME_LENGTH} characters ({len(normalized)})"
        )
    if normalized != normalized.lower():
        errors.append(f"name '{normalized}' must be lowercase")
    if normalized.startswith("-") or normalized.endswith("-"):
        errors.append("name cannot start or end with a hyphen")
    if "--" in normalized:
        errors.append("name cannot contain consecutive hyphens")
    if not all(character.isalnum() or character == "-" for character in normalized):
        errors.append("name may contain only letters, digits, and hyphens")
    directory = unicodedata.normalize("NFKC", skill_dir.name)
    if directory != normalized:
        errors.append(f"directory name '{skill_dir.name}' must match skill name '{normalized}'")
    return errors


def validate_skill_directory(skill_dir: Path) -> list[str]:
    if skill_dir.is_symlink():
        return [f"refusing to follow symlink: {skill_dir}"]
    if not skill_dir.is_dir():
        return [f"skill directory is missing: {skill_dir}"]
    try:
        text = read_bounded(Path("SKILL.md"), skill_dir)
        metadata, body = parse_frontmatter(text)
    except RepoCheckError as exc:
        return [str(exc)]
    errors = validate_skill_metadata(metadata, skill_dir)
    if not body:
        errors.append("SKILL.md body is empty")
    interface = skill_dir / "agents" / "openai.yaml"
    if interface.exists():
        try:
            interface_text = read_bounded(Path("agents/openai.yaml"), skill_dir)
            prompts = re.findall(r"(?m)^[ \t]+default_prompt:(.*)$", interface_text)
            prompt = _field_value(prompts[0]) if len(prompts) == 1 else ""
        except RepoCheckError as exc:
            errors.append(str(exc))
        else:
            name = metadata.get("name", "")
            if name and not re.search(rf"\${re.escape(name)}(?![\w-])", prompt):
                errors.append("agents/openai.yaml default_prompt must reference $<skill name>")
    return errors


def validate_layout(root: Path) -> list[str]:
    errors: list[str] = []
    root_skill = root / "SKILL.md"
    if root_skill.exists() or root_skill.is_symlink():
        errors.append(
            "remove root SKILL.md; the Skills CLI stops at it and never sees skills/"
        )
    skill_dir = root / EXPECTED_SKILL_DIR
    if not skill_dir.is_dir():
        errors.append(f"missing skill directory: {EXPECTED_SKILL_DIR.as_posix()}")
    return errors


def validate_license_text(text: str) -> list[str]:
    errors: list[str] = []
    if COPYRIGHT_PLACEHOLDER in text:
        errors.append("LICENSE appendix copyright placeholder is unfilled")
    if not COPYRIGHT_FILLED.search(text):
        errors.append("LICENSE is missing a filled copyright notice")
    return errors


def validate_readme_text(text: str, skill_name: str, skill_rel: str) -> list[str]:
    errors: list[str] = []
    raw_url = RAW_SKILL_PREFIX + skill_rel
    if raw_url not in text:
        errors.append(f"README must include the raw skill URL {raw_url}")
    if f"--skill {skill_name}" not in text:
        errors.append(f"README installer command must select --skill {skill_name}")
    if "Node.js 22.20.0" not in text:
        errors.append("README must require Node.js 22.20.0 for the Skills CLI")
    if "| Claude Code | `.claude/skills/` | `~/.claude/skills/` |" not in text:
        errors.append("README must keep the Claude Code skill directories")
    if "| Codex, Cursor, Gemini CLI, GitHub Copilot, Grok Build, OpenCode | `.agents/skills/` | `~/.agents/skills/` |" not in text:
        errors.append("README must install Codex, Cursor, Gemini CLI, Copilot, Grok, and OpenCode into .agents/skills/")
    for row in STALE_INSTALL_ROWS:
        if row in text:
            errors.append(f"README still recommends a legacy install row: {row}")
    if "legacy" not in text.lower():
        errors.append("README must label older per-agent skill directories as legacy")
    return errors


def validate_readme_links(root: Path, text: str) -> list[str]:
    errors: list[str] = []
    for match in MARKDOWN_LINK.finditer(text):
        target = match.group(1)
        if target.startswith(("#", "http://", "https://", "mailto:")):
            continue
        local = target.split("#", 1)[0].split("?", 1)[0]
        if not local:
            continue
        try:
            contained_file(root, Path(local))
        except RepoCheckError as exc:
            errors.append(f"README link `{target}` is not a file inside the repository: {exc}")
    return errors


def validate_workflow_text(text: str) -> list[str]:
    errors: list[str] = []
    if not re.search(r"(?m)^permissions:\n(?:[ \t]+\S.*\n)*?[ \t]+contents:[ \t]+read[ \t]*$", text):
        errors.append("workflow must set top-level permissions.contents to read")
    if re.search(r"(?i)contents:\s*write\b|permissions:\s*write-all\b", text):
        errors.append("workflow must not grant write permissions")
    timeouts = re.findall(r"(?m)^[ \t]*timeout-minutes:[ \t]*(\d+)[ \t]*$", text)
    if not timeouts:
        errors.append("workflow must set timeout-minutes")
    elif any(not 1 <= int(value) <= MAX_TIMEOUT_MINUTES for value in timeouts):
        errors.append(f"timeout-minutes must be between 1 and {MAX_TIMEOUT_MINUTES}")
    uses = ACTION_USE.findall(text)
    if not uses:
        errors.append("workflow must pin at least one action")
    for use in uses:
        if not PINNED_ACTION.fullmatch(use):
            errors.append(f"action is not pinned to a full commit SHA: {use}")
    # A later step's settings cannot establish how this checkout ran.
    saw_checkout = False
    for step in re.split(r"(?m)^[ \t]*-[ \t]+", text):
        if not any(use.startswith("actions/checkout@") for use in ACTION_USE.findall(step)):
            continue
        saw_checkout = True
        settings = re.findall(r"(?m)^[ \t]+persist-credentials:[ \t]*(\S+)", step)
        if settings != ["false"]:
            errors.append("actions/checkout must set persist-credentials: false")
        if "true" in settings:
            errors.append("actions/checkout must not persist credentials")
    if not saw_checkout:
        errors.append("workflow must check out the repository with actions/checkout")
    return errors


def _git_paths(root: Path) -> list[Path] | None:
    try:
        completed = subprocess.run(
            ["git", "-C", str(root), "ls-files", "-z", "-c", "-o", "--exclude-standard"],
            check=True,
            capture_output=True,
            timeout=30,
        )
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return None
    paths: list[Path] = []
    for raw in completed.stdout.split(b"\0"):
        if not raw:
            continue
        relative = raw.decode("utf-8", "surrogateescape")
        candidate = Path(relative)
        if candidate.is_absolute() or ".." in candidate.parts:
            raise RepoCheckError(f"git listed an unsafe path: {relative}")
        paths.append(root / candidate)
    return paths


def _walk_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for path in root.rglob("*"):
        if any(part in SKIP_WALK_DIRS for part in path.parts):
            continue
        if path.is_symlink() or path.is_file():
            files.append(path)
    return files


def iter_repo_files(root: Path) -> list[Path]:
    listed = _git_paths(root) if (root / ".git").exists() else None
    if listed is not None:
        return listed
    return _walk_files(root)


def scan_hygiene(root: Path) -> list[str]:
    errors: list[str] = []
    try:
        files = iter_repo_files(root)
    except RepoCheckError as exc:
        return [str(exc)]
    for path in files:
        try:
            text = read_bounded(path, root)
        except RepoCheckError as exc:
            errors.append(str(exc))
            continue
        try:
            relative = path.resolve(strict=True).relative_to(root.resolve(strict=True)).as_posix()
        except (OSError, ValueError):
            relative = path.name
        for pattern, label in HYGIENE_PATTERNS:
            if pattern.search(text):
                errors.append(f"{relative} matches {label}")
    return errors


def validate_repo(root: Path) -> list[str]:
    root = root.resolve(strict=True)
    errors = validate_layout(root)
    skill_dir = root / EXPECTED_SKILL_DIR
    skill_name = EXPECTED_SKILL_DIR.name
    skill_rel = (EXPECTED_SKILL_DIR / "SKILL.md").as_posix()
    # Check the full path before treating the skill directory as a read root.
    try:
        contained_file(root, skill_dir / "SKILL.md")
    except RepoCheckError as exc:
        errors.append(str(exc))
    else:
        errors.extend(validate_skill_directory(skill_dir))
    try:
        errors.extend(validate_license_text(read_bounded(root / "LICENSE", root)))
    except RepoCheckError as exc:
        errors.append(str(exc))
    try:
        readme = read_bounded(root / "README.md", root)
    except RepoCheckError as exc:
        errors.append(str(exc))
    else:
        errors.extend(validate_readme_text(readme, skill_name, skill_rel))
        errors.extend(validate_readme_links(root, readme))
    try:
        workflow = read_bounded(root / WORKFLOW_PATH, root)
    except RepoCheckError as exc:
        errors.append(f"missing or unreadable {WORKFLOW_PATH.as_posix()}: {exc}")
    else:
        errors.extend(validate_workflow_text(workflow))
    for workflow_path in _workflow_files(root):
        if workflow_path == root / WORKFLOW_PATH:
            continue
        try:
            errors.extend(validate_workflow_text(read_bounded(workflow_path, root)))
        except RepoCheckError as exc:
            errors.append(str(exc))
    errors.extend(scan_hygiene(root))
    return errors


def _workflow_files(root: Path) -> list[Path]:
    directory = root / ".github" / "workflows"
    if not directory.is_dir() or directory.is_symlink():
        return []
    files: list[Path] = []
    for path in sorted(directory.iterdir()):
        if path.is_symlink():
            files.append(path)
            continue
        if path.is_file() and path.suffix in {".yml", ".yaml"}:
            files.append(path)
    return files


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if len(arguments) > 1:
        print("usage: validate_repo.py [ROOT]", file=sys.stderr)
        return 2
    root = Path(arguments[0]) if arguments else default_root()
    if not root.is_dir():
        print(f"error: not a directory: {root}", file=sys.stderr)
        return 1
    errors = validate_repo(root)
    if errors:
        for error in errors:
            print(f"error: {error}", file=sys.stderr)
        return 1
    print(f"ok: {root}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
