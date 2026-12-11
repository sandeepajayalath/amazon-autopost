# Weekly queue refill (prompt for a Claude scheduled task)

Use this as the prompt of a weekly Claude Code cloud scheduled task that works on this repository.

---

Refill the product queue of this repository.

1. Read `config.json` (niche), `data/queue.json` and `data/posted.json`.
2. If the queue already holds 10 or more products, stop.
3. Otherwise research popular, well-reviewed products on Amazon for the three
   `categories` in `config.json`: Home & Kitchen, Tech Gadgets and Seasonal Trending
   (Amazon Best Sellers and Movers & Shakers, and reputable recent gift guides and
   "best of" reviews). Seasonal Trending means what fits the next 2 to 4 weeks:
   holidays, weather, back-to-school, summer and so on. Pick enough to bring the
   queue to 14 products, with roughly equal numbers per category, and order the new
   entries so the categories alternate. Put time-sensitive seasonal items first.
4. Use only real products: confirm each ASIN on its Amazon product page. Skip any
   ASIN already in the queue or in `posted.json`, items under 4 stars or with few
   reviews, and anything in restricted categories (adult, weapons, medicines,
   supplements with health claims, alcohol, tobacco).
5. Append each product to `data/queue.json` in this format (see
   `data/queue.example.json`):
   `asin`, `category` (one of the three), `title` (under 60 characters, plain product name), `hook` (one line on
   why someone would want it), `description` (2 to 3 factual sentences, no
   claims you can't verify), `hashtags` (2 to 4, no #), `image` set to "".
6. Never include prices, discounts, star ratings or "best price" claims: they go stale
   and Amazon's rules forbid stale prices. Never copy Amazon's product images.
7. Commit with the message "Refill queue" and push to main.
