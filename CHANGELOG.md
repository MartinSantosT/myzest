# Changelog

## v2.2.2 — Layout fix, part 2

### 🐛 Fixes
- **Desktop layout:** the recipe area was as wide as the whole window plus the sidebar, so the right-most column was cut off. It now fits the screen.

### ⬆️ Updating
`docker compose pull && docker compose up -d` (published image) or `git pull && docker compose down && docker compose up -d --build` (from source). No data changes.

## v2.2.1 — Layout fix

### 🐛 Fixes
- **Desktop layout:** in v2.2.0 two stray closing tags in the top bar pushed the recipe grid to the right of the screen, leaving a large empty area. Fixed.
- The language selector in Settings is larger and easier to use.

### ⬆️ Updating
Same as always: `docker compose pull && docker compose up -d` (published image) or `git pull && docker compose down && docker compose up -d --build` (from source). No data changes.

## v2.2.0 — Translations, Docker Hub and a lot of polish

> Release notes, ready to paste into the GitHub release.

### 🌍 Add your own language
Every text of the app now lives in one JSON file per language (`app/static/locales/`). Adding a language means copying `en.json`, translating it and adding one line to `index.json` — no code. The ES/EN button became a language selector built from that list, browsers get their language automatically on the first visit (a regional variant such as `pt-BR` uses `pt` if that is what exists), and anything not yet translated falls back to English. `scripts/check_locales.py` tells translators what is missing. The whole interface is now translatable — including onboarding, recipe detail, cooking mode, calculator, settings and the sign-in pages, many of which were English-only before.

### 🐳 Official Docker image
Multi-arch image (amd64 + arm64) on Docker Hub, published automatically with every release: `docker run` or `docker compose` without cloning the repository. Building from source keeps working exactly as before. See the README → Quickstart.

### 🔗 Sharing that looks good
- Links to a shared memory now preview with its **Moment Card** on WhatsApp, Telegram, X and Facebook (new public endpoint `/shared/memory/<token>/card.png`).
- WhatsApp / Facebook / Telegram / X buttons inside the Share Moment window, and on the public recipe, memory and cookbook pages; the public link is created for you before sharing. On phones, the native share sheet with the image.
- Shared pages are marked `noindex`, so personal links don't end up in search engines.
- The preview image uses `https://` when Zest runs behind a reverse proxy that sends `X-Forwarded-Proto`.

### 📱 iPhone photos
- The date and place of a memory are now read from **HEIC** photos too (server-side, new `/api/exif`), not only from JPEG.
- `.heic` files are accepted even when the browser doesn't label them as images (typical when uploading from a computer).

### ✨ First steps and everyday use
- New installs get **4 curated example recipes** (instead of 12) in the language of the browser, with an **EXAMPLE** badge. Examples no longer inflate the Total / Favorites / 5★ counters.
- A "Save your first recipe" card while you don't have one of your own, and a last onboarding step pointing to it.
- Recipe detail header and cooking mode fit on phones (icon buttons, collapsible ingredients panel with a counter).
- Linking a memory to a recipe is a search box instead of a long dropdown.
- The steps editor explains that each line is a step and numbers itself.
- Portion calculator: no more floating-point noise (0.30000000004 → 0.3) and nicer fractions (⅛ added).
- Back from a recipe returns to where you were in the list; a recipe opens at the top.

### 🔒 Security — please update
- **Backups, full database export/import and restores are now admin-only.** Before, any signed-in user could download the whole database (every user's data and password hashes), replace it, or restore/delete backups — and public registration is on by default. Every user can still export and import their own recipes as JSON.
- Uploads are validated as real images: a non-image file sent as `image/*` used to be stored as-is and served from the instance (stored XSS). Additional recipe photos now go through the same pipeline as every other upload (validated, HEIC→JPEG, resized).
- Titles and descriptions are escaped in the Open Graph tags of shared pages (stored XSS on public links).
- Deleting an image only works on your own files, and only inside the uploads folder. Before, any signed-in user could delete any other user's photo, and a crafted URL (`../`) could delete files outside the uploads folder. Deleting your example recipes no longer removes the shared example photos other accounts use.
- Backup ZIPs are checked before anything is extracted: only the database and images in `uploads/`; any other path rejects the whole archive.

### 🐛 Fixes
- Saving a new recipe with the servings field left empty failed silently (HTTP 422). It now defaults to 1.
- Code and translation files are served with `Cache-Control: no-cache` (revalidated with ETag), so a browser no longer keeps running the old frontend after an update.

### ⬆️ Updating from v2.1.x
Your data is untouched and there are no manual steps: `git pull && docker compose down && docker compose up -d --build` (from source), or switch to the published image. Existing example recipes stay as they are — the 4-example set applies to new installs; you can delete the old ones from the app. If v2.1.4 showed you the update banner, this is the release it was pointing to.
