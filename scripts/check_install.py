"""Exercise the README's manual installs with sh, curl and PowerShell."""

import re
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from unittest import TestCase, main

ROOT = Path(__file__).resolve().parents[1]
SKILL_PATH = "skills/hesaketvmese-programming-skill/SKILL.md"
SKILL = (ROOT / SKILL_PATH).read_bytes()
URL = "https://raw.githubusercontent.com/CimTS/Hesaketvmese/main/" + SKILL_PATH


class Download(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(404 if self.path == "/missing" else 200)
        body = b"" if self.path == "/empty" else SKILL
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body[:128] if self.path == "/interrupted" else body)

    def log_message(self, *args):
        pass


class ManualInstall(TestCase):
    @classmethod
    def setUpClass(cls):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Download)
        cls.addClassCleanup(server.server_close)
        Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.shutdown)
        cls.endpoint = f"http://127.0.0.1:{server.server_port}"

    def check_examples(self, language, command, suffix=""):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        blocks = re.findall(
            r"^```" + language + r"\n(.*?)^```", readme, re.MULTILINE | re.DOTALL
        )
        (example,) = [block for block in blocks if URL in block]

        def run(project, response):
            script = project / (
                "install.ps1" if language == "powershell" else "install.sh"
            )
            code = example.replace(URL, f"{self.endpoint}/{response}")
            script.write_text(code.rstrip() + suffix + "\n", encoding="utf-8")
            return subprocess.run(
                [*command, script],
                cwd=project,
                timeout=15,
                capture_output=True,
                check=False,
            )

        for case in ("fresh", "existing", "linked", "occupied", "interrupted", "missing", "empty"):
            with self.subTest(case=case), TemporaryDirectory(prefix="demo ") as tmp:
                project = Path(tmp)
                folder = project / ".agents/skills/hesaketvmese-programming-skill"
                entry = folder / "SKILL.md"

                if case == "occupied":
                    folder.mkdir(parents=True)
                    result = run(project, "fresh")
                    self.assertEqual(list(folder.iterdir()), [])
                    self.assertNotEqual(result.returncode, 0)
                    continue
                if case in ("existing", "linked"):
                    shared = project / "shared" if case == "linked" else folder
                    shared.mkdir(parents=True)
                    if case == "linked":
                        folder.parent.mkdir(parents=True)
                        folder.symlink_to(shared, target_is_directory=True)
                    entry.write_bytes(b"local edits")
                    result = run(project, "fresh")
                    self.assertEqual((shared / "SKILL.md").read_bytes(), b"local edits")
                    self.assertEqual(folder.is_symlink(), case == "linked")
                    self.assertNotEqual(result.returncode, 0)
                else:
                    if case != "fresh":
                        result = run(project, case)
                        self.assertFalse(entry.exists(), "published a failed download")
                        self.assertFalse(
                            folder.exists(), "left a folder blocking retry"
                        )
                        self.assertNotEqual(result.returncode, 0)
                    result = run(project, "fresh")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(entry.read_bytes(), SKILL)
                self.assertEqual(list(folder.iterdir()), [entry])

    def test_shell(self):
        self.check_examples("sh", ["sh"])

    def test_shell_in_conditional(self):
        # An outer conditional can suppress 'set -e' inside a subshell.
        self.check_examples("sh", ["sh"], " || exit 1")

    def test_powershell(self):
        self.check_examples(
            "powershell", ["pwsh", "-NoProfile", "-NonInteractive", "-File"]
        )


if __name__ == "__main__":
    main()
