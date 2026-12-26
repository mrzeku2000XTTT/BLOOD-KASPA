"""Regression tests for the offline verifier. No Blood installation required."""
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import verify


class VerifierTests(unittest.TestCase):
    def test_manifest_order_and_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("a", "README.md", "b/child", "__pycache__/cache.pyc", "SOURCE-SHA256.txt"):
                path = root / name
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(b"data")
            names = [line.split(b"  ")[1] for line in verify.source_ledger(root).splitlines()]
            self.assertEqual(names, [b"README.md", b"a", b"b/child"])

    def test_configured_compiler(self):
        with patch.dict(os.environ, {"BLOOD_CC": "my-clang", "VSCMD_VER": "17"}):
            env = verify.native_env()
        self.assertEqual(env["BLOOD_CC"], "my-clang")
        self.assertEqual(env["BLOOD_OFFLINE"], "1")
        self.assertEqual(env["BLOOD_TOOLCHAIN_AUTO"], "0")

    def test_adapter_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "adapter"
            shutil.copytree(verify.ADAPTER, root)
            with patch.object(verify, "ADAPTER", root):
                verify.adapter_exact()
                extra = root / "extra"
                extra.touch()
                with self.assertRaisesRegex(SystemExit, "adapter files"):
                    verify.adapter_exact()
                extra.unlink()
                (root / "README.md").unlink()
                with self.assertRaisesRegex(SystemExit, "adapter files"):
                    verify.adapter_exact()
                (root / "SOURCE-SHA256.txt").write_bytes(verify.source_ledger(root))
                with self.assertRaisesRegex(SystemExit, "adapter ledger"):
                    verify.adapter_exact()


if __name__ == "__main__":
    unittest.main()
