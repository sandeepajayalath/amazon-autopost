"""Usage:
  python -m autopost prepare   pick the next product, make its graphics
  python -m autopost publish   post it to Pinterest, Facebook, Instagram
  python -m autopost preview   prepare + print the posts, post nothing

Set DRY_RUN=1 to print instead of posting.
"""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import content, graphic, linkbio, platforms

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
QUEUE, POSTED, CURRENT = DATA / "queue.json", DATA / "posted.json", DATA / "current.json"


def load(path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def save(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def gh_output(key, value):
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"{key}={value}\n")


def prepare(cfg, dry_run=False):
    if not dry_run and not any(platforms.configured(n) for n in platforms.REQUIRED):
        print("::notice::No platform keys are set yet, so nothing is posted. Add them as repository secrets (see README).")
        gh_output("has_post", "false")
        return None
    if not dry_run and cfg.get("tracking_id", "yourtag-20") in ("", "yourtag-20"):
        print("::notice::tracking_id in config.json is still the placeholder, so nothing is posted. Set your Amazon Associates tracking ID first.")
        gh_output("has_post", "false")
        return None
    queue, posted = load(QUEUE, []), load(POSTED, [])
    done = {p["asin"] for p in posted}
    pending = [q for q in queue if q.get("asin") not in done]

    for bad in [q for q in pending if not content.ASIN_RE.match(q.get("asin", "")) or not q.get("title")]:
        print(f"::warning::Skipping queue entry with a bad ASIN or no title: {bad}")
    pending = [q for q in pending if content.ASIN_RE.match(q.get("asin", "")) and q.get("title")]

    if len(pending) <= cfg.get("low_queue_warning", 5):
        print(f"::warning::Only {len(pending)} product(s) left in data/queue.json. Refill it.")
    if not pending:
        print("Queue is empty: nothing to post.")
        gh_output("has_post", "false")
        return None

    item = pending[0]
    asin = item["asin"]
    pin = graphic.make_graphic(item, cfg, graphic.PIN_SIZE, ROOT / f"docs/pins/{asin}-pin.png",
                               "Shop on Amazon", ROOT)
    ig = graphic.make_graphic(item, cfg, graphic.IG_SIZE, ROOT / f"docs/pins/{asin}-ig.png",
                              "Link in bio", ROOT)
    current = {"item": item, "pin_image": pin.relative_to(ROOT).as_posix(),
               "ig_image": ig.relative_to(ROOT).as_posix()}
    save(CURRENT, current)
    print(f"Prepared {asin}: {item['title']}")
    gh_output("has_post", "true")
    return current


def image_url(rel_path):
    base = os.environ.get("IMAGE_BASE_URL")
    if not base:
        repo = os.environ.get("GITHUB_REPOSITORY")
        branch = os.environ.get("GITHUB_REF_NAME", "main")
        base = f"https://raw.githubusercontent.com/{repo}/{branch}/" if repo else "file:///"
    return base.rstrip("/") + "/" + rel_path


def publish(cfg, dry_run):
    current = load(CURRENT, None)
    if not current:
        print("Nothing prepared.")
        return 0
    item = current["item"]
    link = content.affiliate_link(item, cfg)
    pin_url, ig_url = image_url(current["pin_image"]), image_url(current["ig_image"])

    jobs = {
        "pinterest": lambda: platforms.post_pinterest(content.pinterest(item, cfg), link, pin_url),
        "facebook": lambda: platforms.post_facebook(content.facebook(item, cfg, link), link, cfg),
        "instagram": lambda: platforms.post_instagram(content.instagram(item, cfg), ig_url, cfg),
    }

    if dry_run:
        print(f"\nLINK: {link}\nPIN IMAGE: {pin_url}\nIG IMAGE: {ig_url}")
        print("\n--- PINTEREST ---\n" + json.dumps(content.pinterest(item, cfg), indent=2, ensure_ascii=False))
        print("\n--- FACEBOOK ---\n" + content.facebook(item, cfg, link))
        print("\n--- INSTAGRAM ---\n" + content.instagram(item, cfg))
        print(f"\nConfigured platforms: {[n for n in jobs if platforms.configured(n)] or 'none'}")
        print("DRY RUN: nothing was posted and the queue was not changed.")
        return 0

    results = {}
    for name, job in jobs.items():
        if not platforms.configured(name):
            print(f"Skipping {name}: its secrets are not set.")
            continue
        try:
            results[name] = job()
            print(f"Posted to {name}: {results[name]}")
        except Exception as e:  # keep going with the other platforms
            print(f"::error::{name} failed: {e}")
            results[name] = f"FAILED: {str(e)[:300]}"

    if not results:
        print("::error::No platform is configured. Add the secrets described in README.md.")
        return 1
    if all(str(v).startswith("FAILED") for v in results.values()):
        print("::error::Every platform failed; the product stays in the queue for the next run.")
        return 1

    posted = load(POSTED, [])
    posted.append({"asin": item["asin"], "title": item["title"], "hook": item.get("hook", ""),
                   "link": link, "posted_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                   "results": results})
    save(POSTED, posted)
    save(QUEUE, [q for q in load(QUEUE, []) if q.get("asin") != item["asin"]])
    linkbio.build(posted, cfg, ROOT / "docs/index.html")
    CURRENT.unlink()
    return 1 if any(str(v).startswith("FAILED") for v in results.values()) else 0


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    cfg = load(ROOT / "config.json", None)
    dry_run = os.environ.get("DRY_RUN") == "1"
    if cmd == "prepare":
        prepare(cfg, dry_run)
        return 0
    if cmd == "publish":
        return publish(cfg, dry_run)
    if cmd == "check":
        results = platforms.check(cfg)
        for name, res in results.items():
            print(f"{'::error::' if res.startswith('FAILED') else ''}{name}: {res}")
        return 1 if any(r.startswith("FAILED") for r in results.values()) else 0
    if cmd == "preview":
        return publish(cfg, True) if prepare(cfg, True) else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
