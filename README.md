# UP Basic Teacher News Bot (WordPress + GitHub Actions)

Automatically fetches the latest **UP Basic Education (परिषदीय शिक्षक)** news across multiple **Hindi & English** search queries, removes duplicate stories (both within a run and across previous runs), orders them **latest news first**, and posts them to your **WordPress** blog as **drafts** (ready for quick review before publishing).

Runs **free twice a day at 5:00 AM IST and 3:15 PM IST** using GitHub Actions—no server or paid API needed, and uses only Python 3.12's standard library.

---

## Features

- **Multi-query fetching (Hindi + English):** Pre-configured with UP Basic Shiksha Parishad, transfers/promotions, Shikshamitra/Anudeshak, UPESSC, and UPTET/Super TET queries in [config.json](config.json). Add or remove queries anytime.
- **Custom RSS/Atom feed support:** Optionally add direct RSS feeds (e.g., newspapers or blogs) inside `custom_rss_feeds` in [config.json](config.json).
- **No repeated news (4-layer deduplication):**
  1. Canonical URL hash (ignores `utm_*`, `fbclid`, `gclid`, `www.`, trailing slashes).
  2. Feed item GUID.
  3. Exact normalized headline (preserves Hindi Devanagari matras accurately).
  4. Near-duplicate headline matching across outlets (with a number guard so different vacancy counts or years aren't mistakenly merged).
  - Duplicate stories found across multiple queries are merged so tags are kept and only the **freshest** item is posted.
  - Persistent history is stored in [data/seen_news.json](data/seen_news.json) and committed back automatically by GitHub Actions.
- **Latest news first (guaranteed in WordPress):**
  - Selected articles are filtered and previewed **newest → oldest**.
  - Each post gets the article's real UTC publication date (`date_gmt`), clamped so nothing gets accidentally scheduled in the future.
  - Posts are sent to WordPress **oldest → newest**, so the **newest article receives both the latest `date_gmt` AND the highest WordPress post ID** (appearing first in both your Drafts list and your blog!).
- **Safe draft mode + clean attribution:** Posts are created as `draft` by default, with escaped HTML, clean snippets (redundant Google News boilerplate stripped), IST timestamp, source credit, and a `"Read full article"` link.
- **Zero external dependencies:** Pure Python 3.12 standard library.

---

## Project Structure

```text
up-basic-teacher-news-bot/
├── .github/workflows/fetch_and_post.yml   # Twice daily (5:00 AM & 3:15 PM IST) + manual trigger
├── data/seen_news.json                    # Remembers posted news so nothing repeats
├── src/
│   ├── config.py                          # Loads config.json + environment variables
│   ├── fetcher.py                         # Google News RSS & custom RSS/Atom fetcher
│   ├── dedup.py                           # Multi-layer Hindi/English deduplication
│   ├── wordpress.py                       # WordPress REST API v2 client
│   └── main.py                            # CLI runner
├── tests/test_pipeline.py                 # Automated unit & end-to-end tests
├── config.json                            # Edit your search queries & limits here
└── .env.example                           # Template for optional local testing
```

---

## Setup Guide (Step by Step)

### Step 1: Create a WordPress Application Password
1. Log in to your WordPress admin dashboard (`https://your-site.com/wp-admin`).
2. Go to **Users → Profile** (or create a dedicated Editor/Author user like `newsbot`).
3. Scroll down to **Application Passwords**.
4. Enter a name like `UP News Bot` and click **Add New Application Password**.
5. Copy the generated password immediately (keep the spaces or remove them—either works with WordPress Basic Auth).

> **Note:** Your WordPress site must use `https://` and have **Permalinks** set to anything other than "Plain" so `/wp-json/wp/v2/posts` works properly. Security plugins (like Wordfence/Cloudflare) must allow authenticated REST API requests.

### Step 2: Push this folder to GitHub
Create a **private** GitHub repository (recommended) and push this folder to it:

```bash
cd up-basic-teacher-news-bot
git init
git add .
git commit -m "Initial UP Basic Teacher News Bot"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```

### Step 3: Add WordPress Secrets in GitHub
In your GitHub repository, go to **Settings → Secrets and variables → Actions → New repository secret**, and add:

| Secret Name | Value |
|---|---|
| `WP_SITE_URL` | Your WordPress base URL, e.g. `https://your-blog.com` (no trailing slash) |
| `WP_USERNAME` | Your WordPress username (not email, usually the login username) |
| `WP_APP_PASSWORD` | The Application Password created in Step 1 |
| `WP_POST_STATUS` | *(Optional)* `draft` (default), `pending`, or `publish` |

### Step 4: Enable Write Permission for Actions
In your GitHub repository, go to **Settings → Actions → General → Workflow permissions**:
- Select **Read and write permissions** (required so the bot can update `data/seen_news.json` after posting).
- Click **Save**.

### Step 5: Test Manually First
1. Open the **Actions** tab in your GitHub repository.
2. Click **UP Basic Teacher News Fetch & Post**.
3. Click **Run workflow**.
4. On your first test, check **Preview news without posting to WordPress (`dry_run`)** and inspect the logs.
5. Once satisfied, run it again with `dry_run` **unchecked** to create your first WordPress drafts!

After that, it will run automatically twice every day:
- **5:00 AM IST** (`23:30 UTC` previous day)
- **3:15 PM IST** (`09:45 UTC`)

---

## Customizing Queries, Schedule & Limits

- **Add/edit search queries:** Edit `search_queries` in [config.json](config.json):
  ```json
  {
    "query": "UP बेसिक शिक्षा वेतन DA आदेश",
    "language": "hi",
    "country": "IN",
    "tag": "वेतन एवं DA"
  }
  ```
- **Add direct RSS feeds:** Add objects to `custom_rss_feeds` in [config.json](config.json):
  ```json
  {
    "name": "Amar Ujala Education",
    "url": "https://example.com/rss.xml",
    "language": "hi",
    "tag": "Education"
  }
  ```
- **Change max posts per run:** Edit `fetching.max_posts_per_run` (default: `15` per run) and `fetching.max_age_days` (default: `7`).
- **Change the run time:** Edit the `cron` expressions in [.github/workflows/fetch_and_post.yml](.github/workflows/fetch_and_post.yml) (UTC time; subtract 5 hours 30 minutes from IST). Currently set to `30 23 * * *` (**5:00 AM IST**) and `45 9 * * *` (**3:15 PM IST**).
- **Auto-publish instead of drafts:** Change `wordpress.post_status` to `"publish"` in [config.json](config.json) (or set the `WP_POST_STATUS` secret to `publish`).

---

## Running Locally

```bash
# Preview latest deduplicated news without posting
python3 -m src.main --dry-run --limit 10

# Run with local WordPress credentials
cp .env.example .env
# Edit .env with your WordPress URL, username, and Application Password
python3 -m src.main

# Run automated tests
python3 -m unittest discover -s tests -v
```
