# Versions

Every change to how the reels look, sound or are posted gets a new version. Each version has:
- a **git tag** (`v1`, `v2`, …): the exact code, so we can go back to it;
- a **GitHub Release** with the same name: its final video(s), to watch for reference
  (https://github.com/beingvikasbhadu/history-unboxed/releases);
- an entry here, newest first, in plain words.

---

## v2: the automatic engine (10 Dec 2026) · BUILT, NOT LIVE YET

**Example film:** *The Great Molasses Flood* (Boston, 1919), made by the engine with no hand work. Video in Release `v2`.

Same look, sound, voice and posting as v1 (see below). What is new is that nobody builds the film by hand:
- **Topic:** the next one in `backlog.json` (hidden true stories; 50 to start).
- **Facts:** only from the topic's Wikipedia article. A checker rejects the script if any number or quote on screen is not in the
  article, if the subtitles are English instead of Hinglish, or if the Hindi is formal; the writer gets the problems back (4 tries).
- **Pictures:** public-domain / CC0 / CC BY archive images from Wikimedia Commons, licence read from each file. Gemini looks at each
  one first: what it shows, a catalogue title, the key detail (the crop corners close on it) and whether it is gory (never used).
- **Film:** the same light table, loupe, marks, readings, stamps, quote plate and switch-off ending as v1, laid out by code
  from the script (`engine/film/film.js`, `engine/plan.py`). 60 fps, about 70-90 seconds.
- **Daily run:** four reels built overnight on GitHub, posted at 09:00, 11:00, 18:00 and 21:00 IST to Instagram and Facebook.

**Differences from v1 to know about:** a v1 film was directed shot by shot (e.g. the bouncing truck); v2 films use a fixed set of
moves (loupe dive or hold per line), so they are a little less inventive, and there is no human check before posting.

**Switch:** repo variable `FORMAT_VERSION` = the tag the factory builds with (`v2`, or later ones). Unset = latest code on `main`.

---

## v1: the first format (10 Dec 2026)

**Example film:** Episode 1, *The Emu War* (1932), 1 min 53 s. Videos in Release `v1`:
`emu-war_nosubs.mp4` (the one posted to Instagram), `emu-war.mp4` (Hinglish subtitles burned in, for YouTube/WhatsApp), `poster.jpg`.

- **Story:** told like a friend telling an unbelievable true story: a hook in the first seconds, why it mattered (the people and the stakes), three escalating failures or surprises, a real quote from the time, the numbers, and a twist ending. Every claim has a source in the episode's `FACTS.md`.
- **Voice:** one Hinglish narrator (Google Gemini TTS, voice "Fenrir"), directed for comic timing with a beat before each punchline; sped up 7 % with the pitch kept.
- **Picture:** *Archive Light Table*: real public-domain archive scans on a cool backlit table; a magnifying loupe lands on each one; orange marks (crop corners on faces and objects, a dot and line to each label); readings, counters and stamps ("GUN JAMMED", "REFUSED"); the light switches off at the end, leaving the first picture lit with the title. 1080×1920, **60 fps**.
- **Sound:** two Kevin MacLeod tracks (CC BY 3.0; the credit goes in the caption) that stop dead on jokes; loupe, paper, pen and stamp sounds made in code; loudness −14 LUFS.
- **Subtitles:** Hinglish (Roman script), in the subtitled file and as `subtitles_hinglish.srt`.
- **Posting:** Posting format v1 (see `POSTING.md`): Instagram gets the file without burned-in subtitles, with "Translate your voice with Meta AI" and auto-captions on.

**v1 is hand-made** (one film, built by hand in `episodes/emu-war/`). To rebuild it: `git checkout v1`, then `sh episodes/emu-war/build.sh`. It is not an automatic format, so the factory cannot run on v1.
