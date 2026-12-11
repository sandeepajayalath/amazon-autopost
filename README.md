# Amazon affiliate autopost

Every day, GitHub Actions takes the next product from `data/queue.json` and posts it to:

- **Pinterest**: a branded pin linking to the product, with your tracking ID.
- **Facebook Page**: a link post.
- **Instagram**: the graphic, with "link in bio" in the caption.

Each run also updates a **link-in-bio page** (GitHub Pages, `docs/index.html`) with the newest product at the top. Every post carries the Amazon Associates disclosure. Once a week, a Claude scheduled task refills the queue (`REFILL_PROMPT.md`).

No Amazon images are copied and no prices are shown. Both need the Product Advertising API, which this account doesn't have yet.

## 1. Settings: `config.json`

| Field | What to put |
|---|---|
| `tracking_id` | Your Associates tag, for example `mytag-20` |
| `marketplace` | `www.amazon.com`, or your store such as `www.amazon.co.uk` |
| `niche`, `brand_name`, `brand_handle` | Shown on the graphics and the link page |
| `colors` | Your brand colours |

## 2. Put it on GitHub

1. On github.com, create a new **public** repository named `amazon-autopost`. It must be public so Pinterest and Instagram can fetch the images, and so GitHub Pages is free. No secrets live in the files.
2. Upload this folder: drag the files onto the repo page with "Add file → Upload files", or run:
   ```
   git init -b main
   git add .
   git commit -m "Initial commit"
   git remote add origin https://github.com/YOUR-USERNAME/amazon-autopost.git
   git push -u origin main
   ```
   The `.github` folder must be included. Drag-and-drop in the browser may skip hidden folders.
3. Open **Settings → Pages**. Under Source choose **Deploy from a branch**, then branch `main`, folder `/docs`. Your link page will be `https://YOUR-USERNAME.github.io/amazon-autopost/`. Put that URL in your Instagram bio.

## 3. Connect the platforms (repo secrets)

Add each value under **Settings → Secrets and variables → Actions → New repository secret**. A platform whose secrets are missing is skipped, so you can start with just one.

### Facebook Page + Instagram

Requirements: a Facebook Page, and an Instagram **Business or Creator** account linked to that Page.

1. At developers.facebook.com, create an app of type **Business**.
2. Open **Tools → Graph API Explorer** and select your app. Add these permissions: `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, `instagram_basic`, `instagram_content_publish`. Click **Generate Access Token** and approve.
3. Turn that short-lived token into a long-lived one with the Access Token Debugger ("Extend Access Token").
4. In Graph API Explorer, using the long-lived token, run `me/accounts`. Copy your Page's `id` → secret **`FB_PAGE_ID`** and its `access_token` → secret **`FB_PAGE_TOKEN`**. A Page token made from a long-lived token doesn't expire.
5. Run `YOUR_PAGE_ID?fields=instagram_business_account` and copy the id → secret **`IG_USER_ID`**.

If your posts are visible only to you, switch the app from Development to **Live** mode. For that you'll need a privacy-policy URL, and a page on your GitHub Pages site works.

### Pinterest

Requirement: a Pinterest **business** account with a board.

1. At developers.pinterest.com, create an app. New apps start with **Trial** access, where pins may be visible only to you. Request **Standard** access from the app page.
2. Generate an access token with the scopes `boards:read`, `pins:read` and `pins:write`.
3. Add these secrets:
   - **`PINTEREST_BOARD_ID`**: the id of the target board. It's shown by `GET /v5/boards` in the API explorer.
   - Either **`PINTEREST_ACCESS_TOKEN`** (it expires after about 30 days),
   - or, better, **`PINTEREST_REFRESH_TOKEN`** + **`PINTEREST_APP_ID`** + **`PINTEREST_APP_SECRET`**. The script then gets a fresh token on every run, and the refresh token lasts about a year.

## 4. Test it

1. Add a product to `data/queue.json`. Copy the format from `data/queue.example.json`.
2. Go to **Actions → Daily affiliate post → Run workflow**. "Dry run" is ticked by default, so the log shows the exact posts without publishing anything.
3. Run it again with Dry run unticked to post for real.

After that, it posts automatically every day at 17:00 UTC (12 pm US Eastern). To change the time, or post more often, edit `cron` in `.github/workflows/post.yml`.

## 5. Weekly automatic refill

In Claude Code, run `/schedule`. Create a weekly task for this repository and use the text in `REFILL_PROMPT.md` as its prompt. It researches products in your niche and adds them to the queue. The daily post run warns in its log when 5 or fewer products are left.

Want your own product photos instead of text graphics? Put the image in the repo, for example `photos/B0XXXXXXXX.jpg`, and set the item's `"image"` field to that path.

## Run locally (optional)

```
pip install -r requirements.txt
python -m autopost preview
```

`preview` makes the graphics in `docs/pins/` and prints the posts. It posts nothing.

## When you get API access

Swap the weekly research for a Product Advertising API search. That gives real product photos and automatic bestseller picks. The posting part stays the same.
