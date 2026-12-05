# Contributing to Zest

Thanks for wanting to help! Zest is small on purpose: one container, SQLite, vanilla JavaScript, no build step.

## Translations

The most welcome contribution right now. Each language is one JSON file in `app/static/locales/`, and adding one takes no code at all — the steps are in the README: **[Translations / Contributing a language](README.md#translations--contributing-a-language)**.

Before opening the pull request, run:

```bash
python scripts/check_locales.py <your-language-code>
```

It lists missing keys, extra keys and broken `{placeholders}`. A partial translation is fine — missing texts show in English.

## Bugs and ideas

Open an [issue](https://github.com/MartinSantosT/myzest/issues). For bugs, say what you did, what you expected and what happened, plus your Zest version (shown at `/api/version`) and how you run it (image or source).

## Code

- Keep changes focused; one pull request per fix or feature.
- No new runtime dependencies or build tools without discussing it in an issue first.
- Any text the user sees goes through the locale files (`T('key')` in JavaScript, `data-i18n="key"` in HTML), with the English and Spanish texts.
- Run the app locally (`docker compose up -d --build`) and check your change in the browser, on a phone-sized window too.
