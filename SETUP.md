# Going live: one-time setup

Automatic posting needs four things only you can do (they are your accounts and keys). Nothing posts until step 4.

## 1. Connect the new page to Composio (Instagram + Facebook)
The new Instagram **@history_.unboxed** must be a Professional (Business or Creator) account linked to its Facebook Page.
In a browser, log in to Instagram as **history_.unboxed** first, then tell Claude "connect history unboxed": Claude makes the
Composio connect links (they expire after 10 minutes). Tick the History Unboxed Facebook Page when Facebook asks.
Claude then sets the repo variables `COMPOSIO_IG_ACCOUNT`, `IG_USER_ID`, `COMPOSIO_FB_ACCOUNT`, `FB_PAGE_ID`.

## 2. Add the two keys as repo secrets
https://github.com/beingvikasbhadu/history-unboxed/settings/secrets/actions → New repository secret:
- `GEMINI_API_KEY`: the same Gemini key the katha page uses (or a new one; free tier: it needs 4 voice requests a day here + 3 for katha)
- `COMPOSIO_API_KEY`: the same Composio key as katha-reels

## 3. The trigger (cron-job.org)
GitHub's own schedule skips runs, so (as for the katha page) cron-job.org starts `kick.yml`:
- GitHub → Settings → Developer settings → Fine-grained tokens → open the katha token → Repository access → add **history-unboxed** (Actions: read and write). Or make a new token the same way.
- cron-job.org → Create cronjob: URL `https://api.github.com/repos/beingvikasbhadu/history-unboxed/actions/workflows/kick.yml/dispatches`,
  method POST, body `{"ref":"main"}`, timezone Asia/Kolkata, schedule (crontab) `10,40 0,8,10,17,20 * * *`,
  headers: `Accept: application/vnd.github+json`, `Authorization: Bearer <token>`, `X-GitHub-Api-Version: 2022-11-28`, `Content-Type: application/json`, `User-Agent: cron-job`.
  A test run must return 204.

## 4. Switch it on
Repo variable `AUTOPOST` = `true` (Settings → Secrets and variables → Actions → Variables). To pause everything, set it to `false`.

## What runs when (IST)
| Time | What |
|---|---|
| 00:10 | factory: four GitHub machines each build one reel (about 2-3 hours) and file them in `queue.json` |
| 08:10 | posting run for 09:00: uploads early, goes live at 09:00:00 |
| 10:10 | posting run for 11:00 |
| 17:10 | posting run for 18:00 |
| 20:10 | posting run for 21:00 |

Check what happened: https://github.com/beingvikasbhadu/history-unboxed/actions, and `queue.json` (status `posted HH:MM:SS` or `FAILED`).
Topics come from `backlog.json` in order; `used.json` lists what was used or failed. Add new topics before the list runs out (Claude can).
