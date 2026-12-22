"""Change what the website offers, on every page at once.

    python clipnburn-beta/set_release.py            apply release.json
    python clipnburn-beta/set_release.py Setup.exe  read version, size and SHA-256 from a new installer first

release.json "mode": "free" = download button for the installer; "paid" = Microsoft Store button with the price.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONFIG = HERE / "release.json"


def block(page: str, name: str, html: str) -> tuple[str, int]:
    pattern = re.compile(rf"<!--{name}-->.*?<!--/{name}-->", re.S)
    return pattern.subn(lambda _: f"<!--{name}-->{html}<!--/{name}-->", page)


def main() -> None:
    release = json.loads(CONFIG.read_text(encoding="utf-8"))
    if len(sys.argv) > 1:
        exe = Path(sys.argv[1])
        version = re.fullmatch(r"ClipNBurn-(\d+\.\d+\.\d+)-Beta-Setup\.exe", exe.name)
        assert version, "Expected ClipNBurn-x.y.z-Beta-Setup.exe"
        data = exe.read_bytes()
        assert data[:2] == b"MZ", "Not a Windows installer"
        release.update(version=version[1], size_mb=round(len(data) / 1e6), sha256=hashlib.sha256(data).hexdigest(),
                       download=f"https://github.com/SauDevi/clipnburn-dashboard/releases/download/v{version[1]}-beta/{exe.name}")
        CONFIG.write_text(json.dumps(release, indent=2) + "\n", encoding="utf-8")
    version, price, paid = release["version"], release["price"], release["mode"] == "paid"
    if paid:
        assert release["store"].startswith("https://apps.microsoft.com/"), "Put the Microsoft Store link in release.json first"
        link, label = release["store"], f"Get it on Microsoft Store · {price}"
        small = "For Windows 10 and 11. One-time purchase, no subscription."
        details = f"<p>ClipNBurn costs {price} once. The Microsoft Store installs it and keeps it up to date.</p>"
        offer = {"@type": "Offer", "price": price.lstrip("$"), "priceCurrency": "USD", "url": link}
    else:
        link, label = release["download"], "Download free beta"
        small = f"Version {version} for Windows 10 and 11 · {release['size_mb']} MB · free while in beta, later {price} once"
        details = (f"<ol><li>Open the downloaded file and choose Install. The first setup also downloads what the app needs, so keep the internet on.</li>"
                   f"<li>Windows may say it does not recognize the app, because this beta is not signed yet. Check that the file came from this page before you continue.</li>"
                   f"<li>New versions install by themselves. You can turn that off in About.</li></ol>"
                   f"<p>The beta is free for a limited time. After it, ClipNBurn will be a one-time purchase of {price}, with no subscription.</p>"
                   f"<p class=\"email-address\"><small>SHA-256 of the installer: {release['sha256']}</small></p>")
        offer = {"@type": "Offer", "price": "0", "priceCurrency": "USD", "url": link}
    data = {"@context": "https://schema.org", "@type": "SoftwareApplication",
            "url": "https://saudevi.github.io/clipnburn-dashboard/clipnburn-beta/", "name": "ClipNBurn", "softwareVersion": version,
            "operatingSystem": "Windows 10, Windows 11", "applicationCategory": "MultimediaApplication",
            "description": "Windows desktop app for finding Twitch VOD highlights, editing gaming clips, adding captions and generating social copy.",
            "author": {"@type": "Person", "name": "DevError101"}, "offers": offer}
    if not paid:
        data["downloadUrl"] = link
    button = f'<a class="btn" href="{link}">{label}</a>'
    found = 0
    for path in HERE.rglob("*.html"):
        page = path.read_text(encoding="utf-8")
        for name, html in (("get", button), ("get-small", f"<small>{small}</small>"), ("get-details", details),
                           ("get-data", f'<script type="application/ld+json">{json.dumps(data, ensure_ascii=False)}</script>')):
            page, n = block(page, name, html)
            found += n
        path.write_text(page, encoding="utf-8")
    print(f"{release['mode']}: {version}, {found} places updated")


if __name__ == "__main__":
    main()
