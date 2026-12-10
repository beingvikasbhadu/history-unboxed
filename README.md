# History Unboxed

Short documentary reels about hidden, true stories from around the world, for Instagram **@history_.unboxed** and its Facebook page.
Hinglish narration, real public-domain archive photos and documents on a backlit light table, one magnifying loupe.

| File | What it is |
|---|---|
| `VERSIONS.md` | every version of the page's format, what changed, its final video, and how to switch back |
| `POSTING.md` | how a reel is posted (Posting format v1: no burned-in subtitles + Meta AI voice translation) |
| `LIBRARY.md` | the film library this is built on, and the pinned commit |
| `episodes/<name>/` | one film: script (`lines.json`), picture (`film.js`), sound (`mix.py`), sources, `FACTS.md`, `CREDITS`, `build.sh` |

Rebuild an episode: `sh episodes/emu-war/build.sh` (needs the library clone, its Python venv, Node and ffmpeg 7+).
Final videos are not in git (too big): each version's videos are attached to the GitHub Release of the same name.
