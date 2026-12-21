"""Regression tests for repository validation.

Negative cases build their evidence in temporary directories. Patterns that
the hygiene scanner looks for are assembled at runtime so this file itself
stays clean.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import validate_repo


def _workflow(
    *uses: str,
    permissions: str = "contents: read",
    persist_credentials: str | None = "false",
) -> str:
    steps: list[str] = []
    for index, use in enumerate(uses):
        steps.append(f"      - uses: {use}\n")
        if index == 0 and persist_credentials is not None:
            steps.append(f"        with:\n          persist-credentials: {persist_credentials}\n")
    return (
        f"permissions:\n  {permissions}\n"
        "jobs:\n  test:\n    timeout-minutes: 10\n    steps:\n"
        + "".join(steps)
    )


def _skill(directory: Path, name: str | None = None, description: str = "Use this when testing.", body: str = "Body", extra: str = "") -> None:
    directory.mkdir(parents=True, exist_ok=True)
    skill_name = directory.name if name is None else name
    text = (
        f"---\nname: {skill_name}\ndescription: {description}\n{extra}---\n\n{body}\n"
    )
    (directory / "SKILL.md").write_text(text, encoding="utf-8")


class SkillMetadataTests(unittest.TestCase):
    def test_frontmatter_fences_are_complete_lines(self) -> None:
        text = "---\r\nname: example\r\ndescription: before---after\r\n---\r\nBody\r\n---\r\nEnd"
        meta, body = validate_repo.parse_frontmatter(text)
        self.assertEqual(meta, {"name": "example", "description": "before---after"})
        self.assertEqual(body.splitlines(), ["Body", "---", "End"])
        for broken in ("---name: example\n---\nBody", "---\nname: example\n---oops\nBody"):
            with self.subTest(broken=broken), self.assertRaises(validate_repo.RepoCheckError):
                validate_repo.parse_frontmatter(broken)

    def test_inline_dashes_do_not_hide_invalid_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp) / "example"
            _skill(skill, description="before---after", extra="name: duplicate\n")
            errors = validate_repo.validate_skill_directory(skill)
            self.assertTrue(any("repeats key" in error for error in errors), errors)

    def test_description_comment_is_not_a_value(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp) / "example"
            _skill(skill, description="# fill this in")
            errors = validate_repo.validate_skill_directory(skill)
            self.assertTrue(any("non-empty" in error for error in errors), errors)
            _skill(skill, description='"# Heading"')
            self.assertEqual(validate_repo.validate_skill_directory(skill), [])

    def test_single_line_values_preserve_quotes_and_exclude_comments(self) -> None:
        text = "---\nname: example # note\ndescription: 'A # topic' # note\n---\nBody"
        fields, _ = validate_repo.parse_frontmatter(text)
        self.assertEqual(fields, {"name": "example", "description": "A # topic"})
        with self.assertRaises(validate_repo.RepoCheckError):
            validate_repo.parse_frontmatter('---\ndescription: "unfinished\n---\nBody')

    def test_invocation_is_an_exact_name_in_the_default_prompt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp) / "example"
            _skill(skill)
            interface = skill / "agents" / "openai.yaml"
            interface.parent.mkdir()
            for value in (
                'default_prompt: "Use $example-extra"',
                'default_prompt: "Use $examples"',
                'default_prompt: "Use another" # $example',
                'display_name: "$example"',
                '# default_prompt: "Use $example"',
                'default_prompt: "Use another"\n  default_prompt: "Use $example"',
                'default_prompt: "Use $example"\n  default_prompt: "Use another"',
            ):
                with self.subTest(value=value):
                    interface.write_text(f"interface:\n  {value}\n", encoding="utf-8")
                    errors = validate_repo.validate_skill_directory(skill)
                    self.assertTrue(any("must reference" in error for error in errors), errors)
            interface.write_text('interface:\n  default_prompt: "Use $example."\n', encoding="utf-8")
            self.assertEqual(validate_repo.validate_skill_directory(skill), [])

    def test_matching_directory_is_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = Path(tmp) / "hesaketvmese-programming-skill"
            _skill(skill_dir, extra="license: Apache-2.0\n")
            self.assertEqual(validate_repo.validate_skill_directory(skill_dir), [])

    def test_directory_name_must_match_skill_name(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = Path(tmp) / "Hesaketvmese"
            _skill(skill_dir, name="hesaketvmese-programming-skill")
            errors = validate_repo.validate_skill_directory(skill_dir)
            self.assertTrue(any("must match skill name" in error for error in errors))

    def test_description_limit_is_enforced_on_the_boundary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = Path(tmp) / "bounded-skill"
            _skill(skill_dir, description="Use " + ("x" * 1020))
            self.assertEqual(validate_repo.validate_skill_directory(skill_dir), [])
            _skill(skill_dir, description="Use " + ("x" * 1021))
            errors = validate_repo.validate_skill_directory(skill_dir)
            self.assertTrue(any("description exceeds" in error for error in errors))

    def test_consecutive_hyphens_uppercase_and_unknown_fields_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = Path(tmp) / "bad--name"
            _skill(skill_dir, extra="author: someone\n")
            errors = validate_repo.validate_skill_directory(skill_dir)
            self.assertTrue(any("consecutive hyphens" in error for error in errors))
            self.assertTrue(any("unexpected frontmatter" in error for error in errors))

            upper = Path(tmp) / "Bad-Name"
            _skill(upper)
            errors = validate_repo.validate_skill_directory(upper)
            self.assertTrue(any("lowercase" in error for error in errors))

    def test_empty_body_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = Path(tmp) / "empty-body"
            _skill(skill_dir, body="   ")
            errors = validate_repo.validate_skill_directory(skill_dir)
            self.assertTrue(any("body is empty" in error for error in errors))

    def test_root_skill_file_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "SKILL.md").write_text("placeholder\n", encoding="utf-8")
            nested = root / validate_repo.EXPECTED_SKILL_DIR
            _skill(nested)
            errors = validate_repo.validate_layout(root)
            self.assertTrue(any("root SKILL.md" in error for error in errors))


class LicenseAndWorkflowTests(unittest.TestCase):
    def test_unfilled_copyright_fails_and_filled_notice_passes(self) -> None:
        placeholder = "Copyright " + "[yyyy] [name of copyright owner]"
        self.assertTrue(validate_repo.validate_license_text(placeholder))
        self.assertEqual(
            validate_repo.validate_license_text("   Copyright 2026 CimTS\n"),
            [],
        )

    def test_mutable_tags_and_short_or_non_hex_refs_fail(self) -> None:
        refs = (
            "actions/checkout@v4",
            "actions/checkout@v7",
            "actions/checkout@main",
            "actions/checkout@" + ("a" * 7),
            "actions/checkout@" + ("a" * 39),
            "actions/checkout@" + ("g" * 40),
            "actions/checkout@" + ("A" * 40),
        )
        for ref in refs:
            errors = validate_repo.validate_workflow_text(_workflow(ref))
            self.assertTrue(
                any(error == f"action is not pinned to a full commit SHA: {ref}" for error in errors),
                errors,
            )

    def test_any_full_lowercase_sha_passes(self) -> None:
        checkout_sha = "a" * 40
        setup_sha = "0123456789abcdef" * 2 + "01234567"
        self.assertEqual(len(setup_sha), 40)
        text = _workflow(
            f"actions/checkout@{checkout_sha}",
            f"actions/setup-python@{setup_sha}",
        )
        self.assertEqual(validate_repo.validate_workflow_text(text), [])

    def test_unpinned_companion_action_fails(self) -> None:
        text = _workflow("actions/checkout@" + ("b" * 40), "actions/setup-python@v5")
        errors = validate_repo.validate_workflow_text(text)
        self.assertTrue(
            any(error == "action is not pinned to a full commit SHA: actions/setup-python@v5" for error in errors)
        )

    def test_write_permission_fails(self) -> None:
        text = _workflow(
            "actions/checkout@" + ("c" * 40),
            permissions="contents: write",
        )
        errors = validate_repo.validate_workflow_text(text)
        self.assertTrue(any("write" in error for error in errors))

    def test_missing_credential_flag_fails(self) -> None:
        text = _workflow("actions/checkout@" + ("d" * 40), persist_credentials=None)
        errors = validate_repo.validate_workflow_text(text)
        self.assertTrue(any("persist-credentials: false" in error for error in errors))

    def test_each_checkout_has_its_own_credential_setting(self) -> None:
        checkout = "actions/checkout@" + "a" * 40
        safe = "        with:\n          persist-credentials: false\n"
        second = f"      - uses: {checkout}\n{safe}"
        first = _workflow(checkout, persist_credentials=None)
        for misplaced in (second, "        # persist-credentials: false\n"):
            with self.subTest(misplaced=misplaced):
                errors = validate_repo.validate_workflow_text(first + misplaced)
                self.assertTrue(any("persist-credentials: false" in e for e in errors), errors)
        self.assertEqual(validate_repo.validate_workflow_text(first + safe + second), [])

    def test_commented_checkout_cannot_replace_a_real_step(self) -> None:
        text = _workflow("actions/checkout@" + "a" * 40)
        errors = validate_repo.validate_workflow_text(text.replace("- uses:", "# - uses:"))
        self.assertTrue(any("must check out" in e for e in errors), errors)


class HygieneTests(unittest.TestCase):
    def test_linked_skills_parent_is_rejected_before_parsing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            external = Path(tmp) / "other"
            _skill(external / validate_repo.EXPECTED_SKILL_DIR.name, extra="outside: marker\n")
            (root / "skills").symlink_to(external, target_is_directory=True)
            errors = validate_repo.validate_repo(root)
            self.assertTrue(any("symlink" in error for error in errors), errors)
            self.assertFalse(any("outside" in error for error in errors), errors)

    def test_secret_lan_and_home_path_are_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            secret = "AKIA" + "IOSFODNN7EXAMPLE"
            home = "/home/" + "someone"
            lan = "192.168." + "1.20"
            (root / "notes.txt").write_text(
                f"key {secret}\npath {home}\naddr {lan}\n",
                encoding="utf-8",
            )
            errors = validate_repo.scan_hygiene(root)
            self.assertTrue(any("AWS access key id" in error for error in errors))
            self.assertTrue(any("personal home path" in error for error in errors))
            self.assertTrue(any("private LAN address" in error for error in errors))

    def test_symlink_is_not_followed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            outer = Path(tmp)
            secret = outer / "secret.txt"
            secret.write_text("AKIA" + "IOSFODNN7EXAMPLE\n", encoding="utf-8")
            root = outer / "repo"
            root.mkdir()
            (root / "ok.txt").write_text("plain\n", encoding="utf-8")
            (root / "leak.txt").symlink_to(secret)
            errors = validate_repo.scan_hygiene(root)
            self.assertTrue(any("symlink" in error for error in errors))
            self.assertFalse(any("AWS" in error for error in errors))

    def test_escape_path_is_rejected_without_reading_it(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(validate_repo.RepoCheckError) as caught:
                validate_repo.read_bounded(Path("/etc/passwd"), root)
            self.assertNotIn("root:", str(caught.exception))

    def test_oversized_read_stops_at_the_limit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "big.txt"
            target.write_bytes(b"a" * 32)
            with self.assertRaises(validate_repo.RepoCheckError):
                validate_repo.read_bounded(target, root, limit=16)
            self.assertEqual(validate_repo.read_bounded(target, root, limit=32), "a" * 32)

    def test_unusual_filename_is_not_passed_to_a_shell(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            weird = root / "name; touch injected.txt"
            weird.write_text("plain\n", encoding="utf-8")
            errors = validate_repo.scan_hygiene(root)
            self.assertEqual(errors, [])
            self.assertFalse((root / "injected.txt").exists())

    def test_tracked_symlink_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            outer = Path(tmp)
            secret = outer / "secret.txt"
            secret.write_text("token=" + "'abcdefghij'\n", encoding="utf-8")
            root = outer / "repo"
            root.mkdir()
            (root / "ok.txt").write_text("plain\n", encoding="utf-8")
            (root / "leak.txt").symlink_to(secret)
            subprocess.run(["git", "init"], cwd=root, check=True, capture_output=True)
            subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
            errors = validate_repo.scan_hygiene(root)
            self.assertTrue(any("symlink" in error for error in errors))
            self.assertFalse(any("credential assignment" in error for error in errors))


class ReadmeTests(unittest.TestCase):
    def test_stale_cursor_grok_row_fails(self) -> None:
        text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        stale = text.replace(
            "| Codex, Cursor, Gemini CLI, GitHub Copilot, Grok Build, OpenCode | `.agents/skills/` | `~/.agents/skills/` |",
            "| Cursor / Grok Build | `.cursor/skills/` | `~/.cursor/skills/` |",
        )
        errors = validate_repo.validate_readme_text(
            stale,
            "hesaketvmese-programming-skill",
            "skills/hesaketvmese-programming-skill/SKILL.md",
        )
        self.assertTrue(any("legacy install row" in error for error in errors))

    def test_broken_relative_link_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text("[missing](no-such.md)\n", encoding="utf-8")
            errors = validate_repo.validate_readme_links(root, (root / "README.md").read_text(encoding="utf-8"))
            self.assertTrue(errors)


class RepositoryTests(unittest.TestCase):
    def test_repository_passes(self) -> None:
        self.assertEqual(validate_repo.validate_repo(REPO_ROOT), [])

    def test_cli_passes(self) -> None:
        self.assertEqual(validate_repo.main([str(REPO_ROOT)]), 0)


if __name__ == "__main__":
    unittest.main()
