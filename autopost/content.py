"""Affiliate link and per-platform captions."""
import re

ASIN_RE = re.compile(r"^[A-Z0-9]{10}$")


def affiliate_link(item, cfg):
    return f"https://{cfg['marketplace']}/dp/{item['asin']}?tag={cfg['tracking_id']}"


def _hashtags(item, cfg, limit):
    tags, seen = [], set()
    for t in list(item.get("hashtags", [])) + list(cfg.get("default_hashtags", [])):
        t = re.sub(r"[^\w]", "", str(t))
        if t and t.lower() not in seen:
            seen.add(t.lower())
            tags.append("#" + t)
    return " ".join(tags[:limit])


def pinterest(item, cfg):
    desc = "\n".join(filter(None, [
        cfg["disclosure"], item.get("hook", ""), item.get("description", ""),
        _hashtags(item, cfg, 8),
    ]))
    return {"title": item["title"][:100], "description": desc[:500],
            "alt_text": f"{item['title']}: {item.get('hook', '')}"[:500]}


def facebook(item, cfg, link):
    return "\n\n".join(filter(None, [
        item.get("hook", ""), item.get("description", ""), f"👉 {link}",
        cfg["disclosure"], _hashtags(item, cfg, 5),
    ]))


def instagram(item, cfg):
    return "\n\n".join(filter(None, [
        item.get("hook", ""), item.get("description", ""),
        f"🔗 Link in bio: tap \"{item['title']}\" at the top.",
        cfg["disclosure"], _hashtags(item, cfg, 25),
    ]))[:2200]
