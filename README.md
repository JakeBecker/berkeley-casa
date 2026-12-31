# Quail House — berkeley.casa

Bilingual (English & Japanese) Markdown-driven static website for **Quail House** (1314 Cedar St, Unit B, Berkeley, CA 94702), hosted on GitHub Pages at [https://berkeley.casa/](https://berkeley.casa/).

## Updating Availability or Content

1. Edit the Markdown files in `content/en/` (English) and `content/jp/` (Japanese):
   - `index.md` — Home page & availability announcement (`availability_title` / `availability_text` in frontmatter)
   - `rooms.md` — Room descriptions, status badges (`:::badge available` / `:::badge taken`), and 3-column photo galleries
   - `details.md` — Highlights, general/kitchen/yard amenities, and photos
   - `neighborhood.md` — North Berkeley transit, Walk Scores, groceries, and local spots
   - `contact.md` — Tour hours, phone, email, Google Map, and application link
2. (Optional) Preview locally:
   ```bash
   python3 build.py
   python3 -m http.server 8787 --directory dist
   ```
3. Commit and push to `main` — GitHub Actions builds `dist/` and deploys to `https://berkeley.casa/` (and `/jp/`) automatically.
