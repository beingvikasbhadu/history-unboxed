# Versions

Every change to how the reels look, sound or are posted gets a new version. Each version has:
- a **git tag** (`v1`, `v2`, …): the exact code, so we can go back to it;
- a **GitHub Release** with the same name: its final video(s), to watch for reference
  (https://github.com/beingvikasbhadu/history-unboxed/releases);
- an entry here, newest first, in plain words.

---

## v1: the first format (10 Dec 2026) · CURRENT

**Example film:** Episode 1, *The Emu War* (1932), 1 min 53 s. Videos in Release `v1`:
`emu-war_nosubs.mp4` (the one posted to Instagram), `emu-war.mp4` (Hinglish subtitles burned in, for YouTube/WhatsApp), `poster.jpg`.

- **Story:** told like a friend telling an unbelievable true story: a hook in the first seconds, why it mattered (the people and the stakes), three escalating failures or surprises, a real quote from the time, the numbers, and a twist ending. Every claim has a source in the episode's `FACTS.md`.
- **Voice:** one Hinglish narrator (Google Gemini TTS, voice "Fenrir"), directed for comic timing with a beat before each punchline; sped up 7 % with the pitch kept.
- **Picture:** *Archive Light Table*: real public-domain archive scans on a cool backlit table; a magnifying loupe lands on each one; orange marks (crop corners on faces and objects, a dot and line to each label); readings, counters and stamps ("GUN JAMMED", "REFUSED"); the light switches off at the end, leaving the first picture lit with the title. 1080×1920, **60 fps**.
- **Sound:** two Kevin MacLeod tracks (CC BY 3.0; the credit goes in the caption) that stop dead on jokes; loupe, paper, pen and stamp sounds made in code; loudness −14 LUFS.
- **Subtitles:** Hinglish (Roman script), in the subtitled file and as `subtitles_hinglish.srt`.
- **Posting:** Posting format v1 (see `POSTING.md`): Instagram gets the file without burned-in subtitles, with "Translate your voice with Meta AI" and auto-captions on.

**Switch back to v1 later:** `git checkout v1` (or set the repo variable `FORMAT_VERSION=v1` once automatic posting reads it) and rebuild with the episode's `build.sh`.
