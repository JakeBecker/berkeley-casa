# Quail House — berkeley.casa

Static Markdown-driven website for **Quail House** (1314 Cedar St, Unit B, Berkeley, CA 94702), hosted on GitHub Pages at [https://berkeley.casa/](https://berkeley.casa/).

## Updating Availability or Content

1. Edit the plain Markdown files in `content/`:
   - `content/index.md` — Home page & availability banner (`availability_title` / `availability_text` in frontmatter)
   - `content/rooms.md` — Room descriptions, status badges (`:::badge available` / `:::badge taken`), and photo galleries
   - `content/details.md` — General, kitchen, and yard amenities
   - `content/neighborhood.md` — North Berkeley transit, Walk Scores, groceries, and local spots
   - `content/contact.md` — Tour hours, phone, email, map, and application link
   - `content/jp.md` — Full Japanese page (`日本語`)
2. (Optional) Preview locally:
   ```bash
   python3 build.py
   python3 -m http.server 8000 --directory dist
   ```
3. Commit and push to `main` — GitHub Actions automatically builds `dist/` and deploys to `https://berkeley.casa/` in ~15 seconds.
