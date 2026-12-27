"""Offline regression tests for the public fixture installer."""
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import fetch_public_corpus as corpus


class PublicCorpusTests(unittest.TestCase):
    def test_frozen_rpc_inputs_are_available(self):
        pins = json.loads(corpus.MANIFEST.read_bytes())
        for name in pins:
            self.assertTrue(any(Path(name).is_relative_to(p) for p in corpus.ALLOWED), name)

        port = corpus.ROOT / "blood-port"
        codec = (corpus.ROOT / corpus.CODEC).read_bytes()
        self.assertEqual(hashlib.sha256(codec).hexdigest(), corpus.CODEC_SHA256)
        for package in ("archive-ibd-witness-loopback", "archive-dynamic-joint-rpc-populated"):
            stage = port / package
            for row in (stage / "SOURCE-SHA256.txt").read_text().splitlines():
                digest, path = row.split("  ")
                # The IBD ledger is relative to the checkout, RPC to the package.
                base = corpus.ROOT if package == "archive-ibd-witness-loopback" else stage
                name = (base / path).resolve().relative_to(corpus.ROOT).as_posix()
                if name == corpus.LEGACY_CODEC:
                    self.assertEqual(digest, corpus.CODEC_SHA256)
                elif not name.startswith("blood-port/"):
                    self.assertEqual(pins.get(name), digest, name)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def test_offline_install_and_repeat(self):
        codec = self.root / corpus.CODEC
        codec.parent.mkdir(parents=True)
        codec.write_bytes((corpus.ROOT / corpus.CODEC).read_bytes())
        name = "protocol/flows/src/v10/request_block_bodies.rs"
        ref = self.root / "reference"
        (ref / name).parent.mkdir(parents=True)
        (ref / name).write_bytes(b"sample")
        manifest = self.root / "pins.json"
        manifest.write_text(json.dumps({name: hashlib.sha256(b"sample").hexdigest()}))
        with patch.object(corpus, "ROOT", self.root), patch.object(corpus, "MANIFEST", manifest), \
                patch.object(corpus, "urlopen") as network, patch("sys.stdout", new=io.StringIO()):
            with self.assertRaises(FileNotFoundError):
                corpus.prepare(self.root / "missing")
            corpus.prepare(ref)
            corpus.prepare(ref)
            network.assert_not_called()
        self.assertEqual((self.root / name).read_bytes(), b"sample")
        self.assertEqual((self.root / corpus.LEGACY_CODEC).read_bytes(), codec.read_bytes())

    def test_download_and_cache(self):
        name = "rpc/core/src/model/verbosity.rs"
        data = b"sample"
        expected = hashlib.sha256(data).hexdigest()
        with patch.object(corpus, "ROOT", self.root), patch("sys.stdout", new=io.StringIO()), \
                patch.object(corpus, "urlopen", return_value=io.BytesIO(data)) as network:
            corpus.install(name, expected, None)
            corpus.install(name, expected, None)
            network.assert_called_once_with(corpus.BASE + name, timeout=30)
        self.assertEqual((self.root / name).read_bytes(), data)

    def test_bad_input_and_existing_mismatch(self):
        source = self.root / "bad"
        source.write_bytes(b"wrong")
        with patch.object(corpus, "ROOT", self.root):
            with self.assertRaisesRegex(RuntimeError, "digest mismatch"):
                corpus.install("target", corpus.CODEC_SHA256, source)
            target = self.root / "target"
            self.assertFalse(target.exists())
            target.write_bytes(b"keep")
            with self.assertRaisesRegex(RuntimeError, "overwrite"):
                corpus.install("target", corpus.CODEC_SHA256, source)
            self.assertEqual(target.read_bytes(), b"keep")

    def test_wrpc_address_pin_exact_allowlist(self):
        name = "rpc/wrpc/server/src/address.rs"
        pins = json.loads(corpus.MANIFEST.read_bytes())
        self.assertEqual(pins[name], "372dbc39279ca66bb37fa2b05357180c5ef39f3c4e45692af43c3ff7aed0bc18")
        self.assertIn(name, corpus.ALLOWED)
        self.assertFalse(any(Path("rpc/wrpc/server/src/service.rs").is_relative_to(p) for p in corpus.ALLOWED))

    def test_unsafe_path_is_rejected(self):
        with self.assertRaises(ValueError):
            corpus.local_path(self.root, "../outside")


if __name__ == "__main__":
    unittest.main()
