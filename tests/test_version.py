import unittest

from ci.version import MANIFEST, bump, version


class ReleaseVersion(unittest.TestCase):
    def test_manifest(self):
        self.assertRegex(version(MANIFEST.read_text()), r"^\d+\.\d+\.\d+$")

    def test_bump(self):
        self.assertEqual(bump("3.9.9", "patch"), "3.9.10")
        self.assertEqual(bump("3.9.9", "minor"), "3.10.0")
        self.assertEqual(bump("3.9.9", "major"), "4.0.0")

    def test_invalid_manifest(self):
        for bad in ["01.0.0", "1.2", "1.0.0\nversion: 2.0.0", "3.1.0-rc1"]:
            with self.assertRaises(ValueError):
                version(f"---\nversion: {bad}\n---\nversion: 4.5.6\n")
