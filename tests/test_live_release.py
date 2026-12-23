"""python -m unittest discover tests   (the live 0.5.5 release and its real signature, without the network)"""
import io
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "clipnburn-beta"))
import live_release as live

LIVE = json.loads((Path(__file__).with_name("live_manifest.json")).read_text())
URL = f"https://{live.HOST}/storage/v1/object/sign/clipnburn-private-updates/x?token=t"


def server(answer, installer):
    return lambda request, timeout: io.BytesIO(json.dumps(answer).encode() if request.full_url == live.ENDPOINT else installer)


class Release(unittest.TestCase):
    def test_the_live_signature_is_accepted(self):
        self.assertEqual(live.check(LIVE["manifest"], LIVE["signature"])["version"], "0.5.5")

    def test_a_changed_or_unsigned_release_is_refused(self):
        for change in ({"version": "0.5.6", "filename": "ClipNBurn-0.5.6-Beta-Setup.exe"}, {"size": 5}, {"sha256": "0" * 64}):
            with self.assertRaises(ValueError):
                live.check({**LIVE["manifest"], **change}, LIVE["signature"])
        for signature in ("", LIVE["signature"][::-1]):
            with self.assertRaises(ValueError):
                live.check(LIVE["manifest"], signature)

    def test_a_broken_file_or_foreign_address_is_refused(self):
        for url, installer in ((URL, b"MZ incomplete"), ("https://example.com/x.exe", b"MZ")):
            with self.assertRaises(ValueError):
                live.fetch(server({**LIVE, "download_url": url}, installer))

    def test_a_complete_file_is_returned(self):
        data = b"MZ" + b"1" * 98
        manifest = {**LIVE["manifest"], "size": 100, "sha256": live.hashlib.sha256(data).hexdigest()}
        with patch.object(live, "check", side_effect=lambda m, *a: m):
            self.assertEqual(live.fetch(server({"manifest": manifest, "signature": "", "download_url": URL}, data)), (manifest, data))


if __name__ == "__main__":
    unittest.main()
