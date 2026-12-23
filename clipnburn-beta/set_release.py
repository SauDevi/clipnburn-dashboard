"""Change what the website offers, on every page at once.

    python clipnburn-beta/set_release.py

release.json "mode": "free" = download button; "paid" = Microsoft Store button with the price.
Version, size and fingerprint are not written here: build_render.py fills them in from the published release.
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONFIG = HERE / "release.json"
# build_render.py points this at the installer it has just checked. The unbuilt copy only leads to the website.
DOWNLOAD = "https://clipnburn.onrender.com/#download"
DYNAMIC = ' data-release="file"'
# Between two website builds a newer release can appear. This asks for it and changes the page in place.
# If the answer is missing, nothing changes: the button keeps the installer checked by the last build.
LIVE = """<script data-release="live" data-version="">
(async () => {
  const api = 'https://lyytuzvnkrtxxmtjpdje.supabase.co/functions/v1/clipnburn-download';
  const number = v => v.split('.').reduce((n, x) => n * 10000 + +x, 0);
  try {
    const answer = await fetch(api, {cache: 'no-store'});
    if (!answer.ok) return;
    const r = await answer.json(), shown = document.querySelector('script[data-release="live"]').dataset.version;
    if (!/^\\d{1,4}\\.\\d{1,4}\\.\\d{1,4}$/.test(r.version) || !/^[a-f0-9]{64}$/.test(r.sha256) || shown && number(r.version) <= number(shown)) return;
    document.querySelectorAll('a[data-release="file"]').forEach(a => { a.href = api + '?file=1'; a.textContent = 'Download ClipNBurn'; });
    document.querySelectorAll('[data-release="label"]').forEach(x => x.textContent = `Version ${r.version} (${Math.round(r.size / 1e6)} MB)`);
    document.querySelectorAll('[data-release="sha"]').forEach(x => { x.textContent = 'SHA-256 of the installer: ' + r.sha256; x.hidden = false; });
  } catch { /* offline or blocked: keep the page as it is */ }
})();
</script>"""


def block(page: str, name: str, html: str) -> tuple[str, int]:
    pattern = re.compile(rf"<!--{name}-->.*?<!--/{name}-->", re.S)
    return pattern.subn(lambda _: f"<!--{name}-->{html}<!--/{name}-->", page)


def main() -> None:
    release = json.loads(CONFIG.read_text(encoding="utf-8"))
    price, paid = release["price"], release["mode"] == "paid"
    if paid:
        assert release["store"].startswith("https://apps.microsoft.com/"), "Put the Microsoft Store link in release.json first"
        link, label = release["store"], f"Get it on Microsoft Store · {price}"
        small = "For Windows 10 and 11. One-time purchase, no subscription."
        details = f"<p>ClipNBurn costs {price} once. The Microsoft Store installs it and keeps it up to date.</p>"
        offer = {"@type": "Offer", "price": price.lstrip("$"), "priceCurrency": "USD", "url": link}
    else:
        link, label = DOWNLOAD, "Download ClipNBurn"
        small = f'<span data-release="label">Latest version</span> for Windows 10 and 11 · free while in beta, later {price} once'
        details = (f"<ol><li>Open the downloaded file and choose Install. The first setup also downloads what the app needs, so keep the internet on.</li>"
                   f"<li>Windows may say it does not recognize the app, because this beta is not signed yet. Check that the file came from this page before you continue.</li>"
                   f"<li>The app tells you when a new version is ready.</li></ol>"
                   f"<p>The beta is free for a limited time. After it, ClipNBurn will be a one-time purchase of {price}, with no subscription.</p>"
                   f"<p class=\"email-address\" data-release=\"sha\" hidden></p>")
        offer = {"@type": "Offer", "price": "0", "priceCurrency": "USD", "url": link}
    data = {"@context": "https://schema.org", "@type": "SoftwareApplication",
            "url": "https://saudevi.github.io/clipnburn-dashboard/clipnburn-beta/", "name": "ClipNBurn",
            "operatingSystem": "Windows 10, Windows 11", "applicationCategory": "MultimediaApplication",
            "description": "Windows desktop app for finding Twitch VOD highlights, editing gaming clips, adding captions and generating social copy.",
            "author": {"@type": "Person", "name": "DevError101"}, "offers": offer}
    if not paid:
        data["downloadUrl"] = link
    button = f'<a class="btn"{"" if paid else DYNAMIC} href="{link}">{label}</a>'
    found = 0
    for path in HERE.rglob("*.html"):
        page = path.read_text(encoding="utf-8")
        for name, html in (("get", button), ("get-small", f"<small>{small}</small>"), ("get-details", details), ("get-live", "" if paid else LIVE),
                           ("get-data", f'<script type="application/ld+json">{json.dumps(data, ensure_ascii=False)}</script>')):
            page, n = block(page, name, html)
            found += n
        path.write_text(page, encoding="utf-8")
    print(f"{release['mode']}: {found} places updated")


if __name__ == "__main__":
    main()
