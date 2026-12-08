import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


@unittest.skipUnless(sys.platform == "darwin", "macOS file flags")
class ReleaseMutabilityTests(unittest.TestCase):
    def test_release_rejects_root_and_nested_immutable_entries(self):
        script = (Path(__file__).parent / "release.sh").read_text()
        start = script.index("assert_mutable_bundle() {\n")
        guard = script[start:script.index("\n}\n", start) + 3]
        self.assertLess(script.index('assert_mutable_bundle "$APP_PATH"'),
                        script.index('ditto -c -k --sequesterRsrc'))
        shell = 'fail() { printf "%s\\n" "$1" >&2; exit 1; };\n' + guard + '\nassert_mutable_bundle "$1"'
        with tempfile.TemporaryDirectory() as tmp:
            app = Path(tmp) / "VoiceInk.app"
            helper = app / "Contents" / "Frameworks" / "Updater.app"
            helper.mkdir(parents=True)
            info = app / "Contents" / "Info.plist"
            info.write_text("fixture")

            def check():
                return subprocess.run(["bash", "-c", shell, "mutability-test", str(app)],
                                      capture_output=True, text=True)

            self.assertEqual(check().returncode, 0)
            for target in (app, helper, info):
                with self.subTest(target=target.relative_to(app)):
                    original = target.stat().st_flags
                    try:
                        os.chflags(target, original | stat.UF_IMMUTABLE)
                        result = check()
                        self.assertNotEqual(result.returncode, 0)
                        self.assertIn("Immutable file blocks native updates", result.stderr)
                    finally:
                        os.chflags(target, original)
            self.assertEqual(check().returncode, 0)


if __name__ == "__main__":
    unittest.main()
