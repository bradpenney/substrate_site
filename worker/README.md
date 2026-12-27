# The logbook

An optional sign-in that records which articles have been marked read, the same on every
device. Every page stays public and reads the same signed out; signing in only adds a
"Mark as read" button at the end of each article, ticks in the section contents and on a
topic's cards, and fills in the reading-log page.

| Piece | What it does |
|---|---|
| `worker/index.js` | Runs first for `/api/*` only; everything else is `dist/` as before. Verifies the Cloudflare Access token, reads and writes the log in D1. |
| `worker/schema.sql` | The one table: `(email, path, read_at)`. |
| `worker/index.test.mjs` | `node --test worker/`: real RS256 tokens, forged and expired ones, cross-origin writes, open redirects. No dependencies. |
| `GET /api/audio/<section>/<slug>.mp3` | Narration for signed-in readers, from the private R2 bucket `substrate-audio` (binding `AUDIO`), with byte ranges for seeking. `audio/render.py` makes and uploads the MP3s; `src/components/Listen.astro` plays them in reading order and marks each read when it ends. |
| `src/components/Logbook.astro` | The browser half. Asks the API only after "Sign in" has been used in that browser. |
| Cloudflare Access | Does the signing in (a one-time code by email): no passwords or sessions in this code. |

## Setting it up (once, in the Cloudflare dashboard)

1. **The database.** Storage & databases → D1 SQL database → Create Database, named `substrate-log`.
   Open its Console, paste `worker/schema.sql`, and run it. Note the **Database ID**.
2. **The bucket.** R2 → Create bucket, named `substrate-audio`, no public access. Then R2 Overview → API Tokens →
   Manage → Create Account API token, Object Read & Write, this bucket only. Its values go in `~/.config/substrate-audio/r2.env`
   (chmod 600), laid out like `~/.config/flux-audio/r2.env`. Never in this repo.
3. **Sign-in.** Zero Trust (team `bradpenney`, shared with Flux & Filament) → Access controls → Applications →
   Create new application → Self-hosted and private → Add public hostname.
   - Name: Substrate reading log. Domain: `substrate.bradpenney.io`, path `api`. Session: a month.
   - Policy: Allow, Include → Everyone, as on Flux & Filament. Or Emails → your own address, to keep it to yourself.
     The free plan covers 50 users across both sites.
   - Note the application's **Audience (AUD) tag**.
4. **Wire it in.** Put the Database ID and the AUD tag over the two `"TODO"`s in `wrangler.jsonc`. Neither is a secret.

While either still says TODO, the build leaves out sign-in, the log and the player.

## Signing in

Use "Sign in" at the foot of any page: Access asks for your email, sends a code, and returns
you to the page. To stop, use "Sign out" in the same place.
