# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

"Party Talk" by Ambient Hours: a single-page party hub for a host's monthly Sunday themed nights (up to 15 guests). Tabs: Trivia (5 teams, points), Icebreakers and Diving deep (shuffled card decks), Playlists (link queue + one pinned playlist), Talk (discussion board with topics, replies, pins, auto-archive). No framework, no npm, no dependencies beyond Google Fonts.

## Build and test

Python lives at `C:\Program Files\Python314\python` (there is no Node on this machine).

```
python build.py            # regenerate index.html and docs/index.html (+ manifest)
python build.py --test     # also runs the site in headless Edge and prints a RESULT line
python build.py --assets   # re-render docs/ icons (apple-touch-icon, 192, 512) and og.png link preview
```

Headless Edge's viewport is never narrower than ~500px, so phone-width checks must render the page inside an iframe of the target width (and screenshots sized in exact px, not vw).

Always run `--test` after editing and confirm `errs=[]`. A single top-level script error (e.g. using a `const` before its declaration) silently breaks the whole page, so the intro never opens on space/tap. This has happened before.

## Source vs generated files

- `app.html`: the real source (markup, CSS, JS). Contains the placeholder `@@TRIVIA@@` inside `<script type="text/plain" id="trivia-data">`.
- `trivia.txt`: all trivia questions. Format: `# <key> <Display name>` starts a category; each following line is `question | answer` (split on the last ` | `). Category order in the file is the order of the category buttons. Never put `</script` in it.
- `index.html`: GENERATED. Content-only page (no doctype/head), which is the shape the Claude Artifact tool expects. Do not edit by hand.
- `site/`: GENERATED Vercel site. `index.html` is the same page inside a real `<head>` (title, Open Graph preview tags, apple-touch-icon, manifest for "Add to Home Screen"). The PNGs are only regenerated with `--assets`.
- `docs/`: GENERATED. Only a redirect, so the old GitHub Pages link forwards to the passcode-protected Vercel site. Never put the real site back in `docs/`: the repo is public and Pages has no sign-in.
- `vercel/middleware.js`: the sign-in gate (source, hand-written; deploy.py uploads it as `middleware.js`).

Icebreaker (`ICE`) and Diving deep (`DEEP`) prompts are JS arrays inside `app.html`, not in `trivia.txt`.

## Publishing

Live site (what friends use): https://ambienthours.vercel.app (Vercel project `ambienthours`). To ship: `python build.py --test`, then `python deploy.py`, which uploads `site/` (as `public/`) plus `vercel/middleware.js` through the Vercel API (no CLI or Node needed). It needs a token in `VERCEL_TOKEN` or `~/.vercel-token`; never commit it.

The Vercel site is behind a 4-digit passcode gate (`vercel/middleware.js`, server-side). The code is only in the Vercel env var `PARTY_CODE` (set it with `PARTY_CODE=1234 python deploy.py`); never write it into the repo, which is public. Signing in sets an HttpOnly cookie for a year. `og.png`, the icons and the manifest stay public so link previews work. `/logout` signs a device out. Phones may cache the old page for up to ~10 minutes.

Sign-in asks for a name too; it is kept in a readable `pt_name` cookie that the app uses as the guest's Talk name. Names are recorded in Upstash Redis (`KV_REST_API_URL`/`KV_REST_API_TOKEN` env vars from connecting the database in the Vercel dashboard; redeploy after connecting). `GET /guests` lists names from the last 12 hours, `POST /guests` checks the current guest in. The app (`pullGuests`) fills empty guest slots on each device once per name, every 15 s. Without the database `/guests` returns `{ok:false}`.

The old GitHub Pages link (https://kpienkawa.github.io/party-talk/, `main` `/docs`) only redirects to the Vercel site.

Mobile support target includes iOS 15 Safari: avoid `light-dark()`, `color-mix()` without a fallback, the standalone `translate` property, and `requestSubmit()` without a fallback. Inputs stay at 16px so iOS doesn't zoom on focus.

The page is also published as a Claude artifact: https://claude.ai/artifact/QwvG5sphK56pzMzQRPebcJ. Republish by publishing `index.html` via the Artifact tool (capabilities `db`, `user`, `assets` with `upload: "interact"` carry forward if omitted).

## Architecture: two data modes

The same code runs in two environments and must keep working in both:

1. **Inside Claude** (`window.claude.use('db')` resolves): shared live data via the artifact `db`.
   - `party/main` doc: themes map (`YYYY-MM` -> name), 15 player names, player-to-team assignments, 5 teams `{name, score}`, `pinned` playlist. Written whole with a 350 ms debounce, one write in flight at a time (`saveParty`/`flush`); incoming snapshots are ignored while a local write is pending.
   - Collections `playlist`, `topics`, `replies` (one doc per item; replies reference `topic` id; topics carry `last` activity time and `pinned`).
   - Photos upload through `assets` and are stored as asset ids, displayed via `/_blob/<id>`.
   - Viewers without write access get `readOnly = true`, and `applyRO()` disables inputs.
2. **Standalone / signed-out** (no `window.claude`, or `db` is null): everything falls back to `localStorage` under the `ah:` prefix, and photos become downscaled data URLs. This is the mode friends get from the Vercel link, so data is per device (except the guest names above).

`addDoc`/`patchDoc`/`delDoc` hide the difference between the two modes. All shared or stored values go through the `norm`/`NORM.*` sanitizers and are escaped with `esc()` before rendering. Keep that invariant.

Per-device UI state (`ui`: current tab, trivia deck order/position, deck positions, points value, undo history, open threads) stays in localStorage only.

## Conventions that matter to the host

- Look: a single fixed dark-purple palette (CSS variables at the top of `<style>`, `color-scheme: dark` forced). Accents are violet `--acc`, `--pink` and `--blue`. Instrument Serif is used ONLY for the "party talk" wordmark; everything else is Figtree at lighter weights (500 max for prompts). The host disliked the four-point "sparkle/diamond" shape as looking AI-made; decorative marks are hearts.
- Content tone: prompts should be interesting, not cringey or cheesy. The host vets all content. Trivia should be challenging and specific but not impossible. Skidmore questions are deliberately limited to facts that could be verified.
- Default theme fallback: `DEFAULT_THEMES` (`'2026-11': 'Casino'`).
