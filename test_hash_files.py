"""Automated tests for hash_files.py. Run with:  python3 -m unittest -v"""

import contextlib
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

import hash_files

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hash_files.py")

# Official reference values (NIST / well-known test vectors)
EMPTY_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
ABC_SHA256 = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
ABC_SHA1 = "a9993e364706816aba3e25717850c26c9cd0d89d"


class HashFileTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, data):
        path = os.path.join(self.dir, name)
        with open(path, "wb") as f:
            f.write(data)
        return path

    def test_known_vectors(self):
        self.assertEqual(hash_files.hash_file(self.write("e", b"")), EMPTY_SHA256)
        abc = self.write("abc", b"abc")
        self.assertEqual(hash_files.hash_file(abc), ABC_SHA256)
        self.assertEqual(hash_files.hash_file(abc, "sha1"), ABC_SHA1)

    def test_same_file_same_hash(self):
        path = self.write("a.txt", b"hello world")
        self.assertEqual(hash_files.hash_file(path), hash_files.hash_file(path))

    def test_one_character_change(self):
        path = self.write("a.txt", b"hello world")
        before = hash_files.hash_file(path)
        self.write("a.txt", b"hello worle")
        self.assertNotEqual(before, hash_files.hash_file(path))

    def test_large_file_chunked(self):
        # bigger than one chunk and not a multiple of 4096
        data = os.urandom(hash_files.CHUNK_SIZE * 50 + 123)
        path = self.write("big.bin", data)
        self.assertEqual(hash_files.hash_file(path), hashlib.sha256(data).hexdigest())

    def test_missing_file_returns_none(self):
        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertIsNone(hash_files.hash_file(os.path.join(self.dir, "nope.txt")))
        self.assertIn("File not found", err.getvalue())

    @unittest.skipIf(hasattr(os, "geteuid") and os.geteuid() == 0, "root can read anything")
    @unittest.skipIf(sys.platform == "win32", "chmod does not block reads on Windows")
    def test_unreadable_file_returns_none(self):
        path = self.write("locked.txt", b"secret")
        os.chmod(path, 0)
        try:
            with contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertIsNone(hash_files.hash_file(path))
            self.assertIn("Permission denied", err.getvalue())
        finally:
            os.chmod(path, 0o600)

    def test_folder_skips_subdirectories(self):
        self.write("a.txt", b"a")
        os.mkdir(os.path.join(self.dir, "sub"))
        self.assertEqual(list(hash_files.hash_folder(self.dir)), ["a.txt"])

    def test_missing_folder_returns_empty(self):
        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(hash_files.hash_folder(os.path.join(self.dir, "nope")), {})
        self.assertIn("Folder not found", err.getvalue())


class CommandLineTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, SCRIPT, *args],
                              capture_output=True, text=True)

    def test_default_folder_works_from_any_directory(self):
        with tempfile.TemporaryDirectory() as other:
            result = subprocess.run([sys.executable, SCRIPT], cwd=other,
                                    capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)
        self.assertIn("file1.txt", result.stdout)

    def test_save_and_compare_exit_codes(self):
        with tempfile.TemporaryDirectory() as d:
            folder = os.path.join(d, "f")
            os.mkdir(folder)
            target = os.path.join(folder, "x.txt")
            with open(target, "w") as f:
                f.write("original")
            baseline = os.path.join(d, "baseline.json")

            self.assertEqual(self.run_cli(folder, "--save", baseline).returncode, 0)
            with open(baseline) as f:
                self.assertEqual(json.load(f)["algorithm"], "sha256")

            unchanged = self.run_cli(folder, "--compare", baseline)
            self.assertEqual(unchanged.returncode, 0)
            self.assertIn("unchanged", unchanged.stdout)

            with open(target, "w") as f:
                f.write("originaL")
            changed = self.run_cli(folder, "--compare", baseline)
            self.assertEqual(changed.returncode, 1)
            self.assertIn("[MODIFIED]  x.txt", changed.stdout)

    def test_bad_baseline_is_clean_error(self):
        with tempfile.TemporaryDirectory() as d:
            bad = os.path.join(d, "bad.json")
            with open(bad, "w") as f:
                f.write("not json")
            result = self.run_cli("--compare", bad)
        self.assertEqual(result.returncode, 2)
        self.assertNotIn("Traceback", result.stderr)

    def test_save_to_unwritable_path_is_clean_error(self):
        with tempfile.TemporaryDirectory() as d:
            result = self.run_cli("--save", os.path.join(d, "missing_dir", "b.json"))
        self.assertEqual(result.returncode, 2)
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
