"""Build only public ClipNBurn pages; never serve the analytics dashboard."""
from pathlib import Path
from urllib.request import urlopen, Request
import os, shutil, re, hashlib, json, base64, sys
from xml.etree import ElementTree as ET

sys.path.insert(0,str(Path("clipnburn-beta").resolve()))  # also when the build command does not start this file directly
from live_release import fetch

src=Path("clipnburn-beta")
out=Path("clipnburn-public")
if out.exists():
    shutil.rmtree(out)
out.mkdir()
old="https://saudevi.github.io/clipnburn-dashboard/clipnburn-beta/"
origin=os.environ.get("RENDER_EXTERNAL_URL","https://clipnburn.onrender.com").rstrip("/")+"/"
assert origin.startswith("https://")
logo="https://clipnburn.netlify.app/logo.png"
local_logo=src/"logo.png"
if local_logo.is_file():
    data=local_logo.read_bytes()
else:
    with urlopen(Request(logo,headers={"User-Agent":"ClipNBurn-SiteBuild/1.0"}),timeout=30) as response:
        data=response.read(5000001)
assert hashlib.sha256(data).hexdigest()=="5d02d8d797885526fa4f2cdeb151af92d493f608f49bce940e9317e422f4170d", "Original logo hash mismatch"
(out/"logo.png").write_bytes(data)
# Keep the legacy static installer path when a build can verify the latest release.
# Every download button itself always uses the live, signed updater facade.
release=None
status="no installer: paid mode"
if json.loads((src/"release.json").read_text(encoding="utf-8"))["mode"]=="free":
    try:
        release,installer=fetch()
        (out/"download").mkdir()
        (out/"download"/"ClipNBurn-Beta-Setup.exe").write_bytes(installer)
        status=f"installer checked: {release['version']} {release['size']} {release['sha256']}"
    except Exception as problem:  # never let an unchecked file or a dead link reach the page
        release=None
        status=f"no installer: {type(problem).__name__} {getattr(problem,'code','')}".strip()
    print(status)
(out/"build-status.txt").write_text(status+"\n",encoding="utf-8")
def show_release(h):
    # A single permanent URL resolves the latest successfully published release at click time,
    # even if JavaScript is blocked or the site has not rebuilt since that release.
    download="https://lyytuzvnkrtxxmtjpdje.supabase.co/functions/v1/clipnburn-download?file=1"
    h=h.replace('data-release="file" href="'+origin+'#download"','data-release="file" href="'+download+'"')
    if release is None:
        # The live facade checks the signed manifest before offering the installer.
        return h
    h=h.replace('<span data-release="label">Latest version</span>',f'<span data-release="label">Version {release["version"]} ({round(release["size"]/1e6)} MB)</span>')
    h=h.replace('data-release="sha" hidden></p>',f'data-release="sha">SHA-256 of the installer: {release["sha256"]}</p>')
    return h.replace('data-release="live" data-version=""',f'data-release="live" data-version="{release["version"]}"')
for p in src.rglob("*.html"):
    target=out/p.relative_to(src)
    target.parent.mkdir(parents=True,exist_ok=True)
    h=p.read_text(encoding="utf-8").replace(old,origin).replace(logo,origin+"logo.png")
    h=show_release(h)
    target.write_text(h,encoding="utf-8")
screenshots=out/"screenshots"
screenshots.mkdir(exist_ok=True)
count=0
for n in range(1,5):
    bundle=json.loads((src/f"screenshot-assets-{n}.json").read_text(encoding="utf-8"))
    for name, encoded in bundle.items():
        assert re.fullmatch(r"clipnburn-[a-z0-9-]+\.png", name), name
        image=base64.b64decode(encoded,validate=True)
        assert image.startswith(b"\x89PNG\r\n\x1a\n"), name
        (screenshots/name).write_bytes(image)
        count+=1
assert count==16 and len(list(screenshots.glob("*.png")))==16
sitemap=(src/"sitemap.xml").read_text(encoding="utf-8").replace(old,origin)
ET.fromstring(sitemap)
(out/"sitemap.xml").write_text(sitemap,encoding="utf-8")
(out/"robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: "+origin+"sitemap.xml\n",encoding="utf-8")
key="8433d1ec6298446bb64c07d7d0d10215"
(out/(key+".txt")).write_text(key,encoding="ascii")
(out/"404.html").write_text('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Page not found | ClipNBurn</title><body style="background:#13111c;color:#f6f2fa;font:18px system-ui;padding:3rem"><h1>Page not found</h1><a href="/" style="color:#c19aff">Return to ClipNBurn</a></body></html>',encoding="utf-8")
assert (out/"index.html").is_file()
assert 'id="beta-access"' in (out/"index.html").read_text()
if release:
    assert f'data-version="{release["version"]}"' in (out/"index.html").read_text(encoding="utf-8")
print("Public site built:",origin)
print("Public HTML pages:",len(list(out.rglob("*.html"))))
