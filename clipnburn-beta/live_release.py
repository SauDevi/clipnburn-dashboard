"""Read the release testers' apps get, and prove it is genuine before the website offers it."""
import base64
import hashlib
import json
import re
import time
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

HOST = "lyytuzvnkrtxxmtjpdje.supabase.co"
ENDPOINT = f"https://{HOST}/functions/v1/clipnburn-updates-v2"
# The same public key the ClipNBurn app trusts (clipmaker/private_updates.py). It is not a secret.
PUBLIC_N = int("C17D42BA7CF97A7F7870ADAFF6A988C9FC61628F5E5333925218BC5710D9EC6946D8395EF82695F66309BC975485573EFFD1FA014369E35BDE4AF16EA0148CA788800A97FEB1F4623F92567A2AAE2898B4908EEE6AB9D46E9CA7BC596C62FDC363724434363C668211F99E38FC08D8C92A97573B6B015DDB04F910B983F7F730138825F089F6B65463B30152022ABA747EFD66986D3EC72F491A6FC9E114A6F14A7E8D2B4D825E49DAAA00AC1D15EAC914200B629542A9B81D6D71CF32CE8E79D6C2CA07988037ABB51F0067FFF1D67552E0B1F8A8F5FF89D714626322EDD67CC7406480D38F5C60B3B920FB24E2A546B6F9E418D88820BE9A074A6AB5AB81887881F0746F793F744779095AA1990867A1186002ECDF687B9DD07747C8107E9CAD0FB5FC686C330148C86B6B39A445D5DD8B97A476C01F8AF4B6CBBFECBAEB71474486F470B0966AE209A4C298165E4CC5D67490CB1AC5D1B03432B9223D5E0F96D6E2E27F1FB4A4C25BD4CD806B27EACAC7A74C27E4136B077C769EF346E73B", 16)
PUBLIC_E = 65537
MAX_BYTES = 100 * 1024 * 1024


def check(manifest: dict, signature: str, n: int = PUBLIC_N) -> dict:
    if set(manifest) != {"version", "filename", "size", "sha256", "notes"}:
        raise ValueError("Incomplete release")
    if not re.fullmatch(r"\d{1,4}\.\d{1,4}\.\d{1,4}", manifest["version"]) or manifest["filename"] != f"ClipNBurn-{manifest['version']}-Beta-Setup.exe":
        raise ValueError("Unexpected release name")
    if type(manifest["size"]) is not int or not 0 < manifest["size"] <= MAX_BYTES or not re.fullmatch("[a-f0-9]{64}", manifest["sha256"]):
        raise ValueError("Unexpected release size or fingerprint")
    signed = base64.b64decode(signature, validate=True)
    length = (n.bit_length() + 7) // 8
    if len(signed) != length:
        raise ValueError("Release is not signed")
    text = json.dumps(manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    digest = bytes.fromhex("3031300d060960864801650304020105000420") + hashlib.sha256(text).digest()
    if pow(int.from_bytes(signed, "big"), PUBLIC_E, n).to_bytes(length, "big") != b"\0\1" + b"\xff" * (length - len(digest) - 3) + b"\0" + digest:
        raise ValueError("Release signature is wrong")
    return manifest


def fetch(opener=urlopen, n: int = PUBLIC_N, tries: int = 3, pause: float = 5) -> tuple[dict, bytes]:
    """The published release and its complete installer. Raises if anything does not match."""
    for attempt in range(tries):
        try:
            request = Request(ENDPOINT, data=b'{"current":"0.0.1"}', headers={"Content-Type": "application/json", "User-Agent": "ClipNBurn-SiteBuild/1.0"}, method="POST")
            with opener(request, timeout=30) as response:
                answer = json.loads(response.read(65537))
            manifest = check(answer["manifest"], answer["signature"], n)
            url = urlsplit(answer["download_url"])
            if (url.scheme, url.netloc) != ("https", HOST) or not url.path.startswith("/storage/v1/object/sign/clipnburn-private-updates/"):
                raise ValueError("Unexpected download address")
            with opener(Request(answer["download_url"]), timeout=120) as response:
                data = response.read(manifest["size"] + 1)
            if len(data) != manifest["size"] or data[:2] != b"MZ" or hashlib.sha256(data).hexdigest() != manifest["sha256"]:
                raise ValueError("Installer is incomplete or changed")
            return manifest, data
        except OSError:
            if attempt == tries - 1:
                raise
            time.sleep(pause)
    raise RuntimeError("unreachable")
