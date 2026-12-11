"""Builds docs/index.html, the link-in-bio page served by GitHub Pages."""
from html import escape

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{brand} · Shop the posts</title>
<style>
  body {{ margin: 0; font-family: system-ui, sans-serif; background: {bg}; color: {fg}; }}
  main {{ max-width: 560px; margin: 0 auto; padding: 32px 16px 48px; }}
  h1 {{ font-size: 1.4rem; text-align: center; margin: 0 0 4px; }}
  .handle {{ text-align: center; opacity: .8; margin: 0 0 12px; }}
  .note {{ font-size: .8rem; text-align: center; opacity: .75; margin: 0 0 24px; }}
  a.card {{ display: block; text-decoration: none; color: inherit; background: rgba(255,255,255,.08);
           border-radius: 14px; padding: 14px 16px; margin-bottom: 12px; }}
  a.card:hover, a.card:focus {{ background: rgba(255,255,255,.16); }}
  .t {{ font-weight: 700; }}
  .h {{ font-size: .9rem; opacity: .85; margin-top: 4px; }}
  .cta {{ display: inline-block; margin-top: 8px; font-size: .85rem; font-weight: 700; color: {accent}; }}
</style>
</head>
<body>
<main>
  <h1>{brand}</h1>
  <p class="handle">{handle}</p>
  <p class="note">{disclosure}</p>
{cards}
</main>
</body>
</html>
"""

CARD = """  <a class="card" href="{link}" rel="sponsored nofollow noopener" target="_blank">
    <div class="t">{title}</div>
    <div class="h">{hook}</div>
    <span class="cta">Shop on Amazon →</span>
  </a>"""


def build(posted, cfg, out_path, limit=60):
    cards = "\n".join(
        CARD.format(link=escape(p["link"]), title=escape(p["title"]), hook=escape(p.get("hook", "")))
        for p in reversed(posted[-limit:])
    ) or '  <p class="note">New finds coming soon.</p>'
    c = cfg["colors"]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(PAGE.format(
        brand=escape(cfg["brand_name"]), handle=escape(cfg["brand_handle"]),
        disclosure=escape(cfg["disclosure"]), cards=cards,
        bg=c["background"], fg=c["text"], accent=c["accent"],
    ), encoding="utf-8")
