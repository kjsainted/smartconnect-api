from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from deploy import sync_ec2_domain as domain


class DomainTests(unittest.TestCase):
    old = "34-200-252-76.sslip.io"
    new = "44-200-3-4.sslip.io"

    def config(self, host):
        return (f"DOMAIN={host}\nDJANGO_ALLOWED_HOSTS={host}\n"
                f"DJANGO_CSRF_TRUSTED_ORIGINS=https://{host}\n"
                f"DB_PASSWORD=unchanged-{self.old}\n")

    def test_only_three_fields_change(self):
        self.assertEqual(domain.updated_env(self.config(self.old), self.new), self.config(self.new))

    def test_preserve_custom_configuration(self):
        for text in [self.config("example.org"), self.config(self.old) + "DOMAIN=other\n",
                     self.config(self.old).replace("https://", "http://")]:
            with self.assertRaises(ValueError):
                domain.updated_env(text, self.new)

    def test_restart_uses_current_file_and_preserves_db(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(domain.subprocess, "run") as run:
            path = Path(directory) / ".env"
            path.write_text(self.config(self.old))
            with patch.object(domain,"ENV",path):
                domain.sync(self.new)
                before = path.stat()
                domain.sync(self.new)
                self.assertEqual(before.st_ino, path.stat().st_ino)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(path.read_text(), self.config(self.new))
            args = run.call_args.args[0]
            self.assertIn("--no-deps", args)
            self.assertEqual(args[-2:], ["web", "caddy"])
            self.assertNotIn("db", args)
