# Breach Watch

A free, self-updating dashboard for payment processor breaches, AI agent swarm attacks and data breaches.

- `index.html` is the page. It loads `data/news.json` (the live wire) and `data/featured.json` (hand-picked stories), and refreshes every 5 minutes.
- `scripts/fetch_news.py` reads public security news feeds, keeps relevant headlines and writes `data/news.json`. It uses only the Python standard library.
- `.github/workflows/update-news.yml` runs the script about every 30 minutes on GitHub for free and saves the result.

Total cost: $0. You need a free GitHub account.

## Set up (about 10 minutes)

1. **Create a repository.** On github.com click **New repository**, name it `breach-watch`, set it to **Public**, and create it.
2. **Upload the files.** Unzip this package. In the new repo choose **Add file > Upload files** and drag in everything, including the `.github` folder. If your file manager hides folders that start with a dot, turn on "show hidden files", or upload `.github/workflows/update-news.yml` separately with **Add file > Create new file** and the name `.github/workflows/update-news.yml`. Commit.
3. **Turn on GitHub Pages.** Go to **Settings > Pages**. Under **Build and deployment**, set **Source** to **Deploy from a branch**, pick the `main` branch and the `/ (root)` folder, and save. After a minute your site is live at `https://YOUR-USERNAME.github.io/breach-watch/`.
4. **Allow the update job to save.** Go to **Settings > Actions > General**, scroll to **Workflow permissions**, choose **Read and write permissions**, and save.
5. **Run the first update.** Open the **Actions** tab, choose **Update news**, click **Run workflow**. When it finishes (under a minute), reload your site. The live wire fills in. From then on it runs by itself.

## Day-to-day

- **Add a featured story:** edit `data/featured.json` on GitHub (pencil icon) and copy an existing entry. `cat` must be `payments`, `ai`, `breach` or `cloud`. `sev` must be `crit`, `elev` or `info`. Write the summary in your own words and link the source.
- **Add or remove news feeds:** edit the `FEEDS` list at the top of `scripts/fetch_news.py`.
- **Tune what counts as relevant:** edit the keyword lists (`PAYMENTS`, `AI_TERMS`, `BREACH`, `CLOUD`, `CRITICAL`) in the same file.
- **Custom address:** in **Settings > Pages** you can add your own domain.

## Troubleshooting

- **Page says "No data yet":** run the workflow once by hand (step 5). Opening `index.html` straight from your computer will not work, because browsers block loading the data files. Use the GitHub Pages address, or run `python3 -m http.server` in this folder and open `http://localhost:8000`.
- **The Action fails on "Save changes":** check step 4.
- **"Wire is behind" shows on the page:** GitHub pauses scheduled jobs in a repo with no activity for 60 days. Open the Actions tab and re-enable the workflow, or edit any file.
- **A feed shows no stories:** the Action log lists any feed that failed ("Skipped: ..."). Publishers sometimes change feed addresses. Update the URL in `FEEDS`.
- **Updates don't appear on the site:** Pages can take a couple of minutes to rebuild after each save.

## Notes

- The live wire stores only headlines, links, source names and dates. Readers go to the original article.
- Automatic keyword filtering will sometimes include a story that is not really about breaches or miss one that is. The featured list is where you put the stories you want to guarantee.
- This is an awareness tool. It does not confirm that any company or person was affected.
