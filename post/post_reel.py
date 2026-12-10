"""History Unboxed (copied from katha-reels): post a finished reel to Instagram + Facebook at an exact time.
Usage: python post/post_reel.py episodes/<id> <public_video_url>     env POST_AT=<unix time> (blank = now)
Everything is uploaded and processed before POST_AT; at POST_AT Instagram is published, the private YouTube Short goes public,
and Facebook (scheduled ahead) publishes itself.
Route A (preferred): Composio  — env COMPOSIO_API_KEY, COMPOSIO_IG_ACCOUNT (connected account id), IG_USER_ID, COMPOSIO_USER_ID (optional)
Route B: Instagram Graph API   — env IG_ACCESS_TOKEN, IG_USER_ID
Writes episodes/<id>/posted.json with the media id and permalink.
"""
import json, os, sys, time, urllib.request, urllib.error
from pathlib import Path


def http(method, url, body=None, headers=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=300) as r: return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{method} {url.split('?')[0]} -> {e.code}: {e.read().decode(errors='ignore')[:500]}")


def composio(mcp, slug, args, account=None):
    """Run one Composio tool through the Connect MCP endpoint, pinned to the page's connected account."""
    account = account or os.environ.get("COMPOSIO_IG_ACCOUNT")
    if not account: raise RuntimeError("COMPOSIO_IG_ACCOUNT is not set: refusing to post (no default account, so a reel never lands on another page)")
    r = mcp.tool("COMPOSIO_MULTI_EXECUTE_TOOL", {"tools": [{"tool_slug": slug, "arguments": args, "account": account}],
                                                  "sync_response_to_workbench": False, "thought": "post the History Unboxed reel", "current_step": slug})
    txt = json.dumps(r)
    if '"successful": false' in txt and not find(r, "id", "creation_id", "media_id"): raise RuntimeError(f"{slug} failed: {txt[:600]}")
    return r


def find(d, *keys):
    """Pull the first matching key out of a nested tool response."""
    if isinstance(d, dict):
        for k in keys:
            if d.get(k) and not isinstance(d.get(k), (dict, list)): return d[k]
        for v in d.values():
            r = find(v, *keys)
            if r: return r
    elif isinstance(d, list):
        for v in d:
            r = find(v, *keys)
            if r: return r
    return None


def ig_prepare(url, caption, ig):
    """Step 1, before the slot: create the Reels container and wait until Instagram has processed the video."""
    from composio_mcp import MCP
    mcp = MCP()
    cap = caption.replace("#", "%23") if os.environ.get("CAPTION_HASH_ENCODE", "0") == "1" else caption   # plain '#' renders correctly (verified 2026-12-07)
    c = composio(mcp, "INSTAGRAM_POST_IG_USER_MEDIA", {"ig_user_id": ig, "media_type": "REELS", "video_url": url, "caption": cap, "share_to_feed": True})
    cid = find(c, "id", "creation_id"); print("instagram container", cid, flush=True)
    if not cid: raise RuntimeError(f"no container id: {json.dumps(c)[:600]}")
    for _ in range(60):   # ~10 min
        try: code = find(composio(mcp, "INSTAGRAM_GET_POST_STATUS", {"creation_id": str(cid)}), "status_code")
        except Exception as e: print("status check failed (publish will wait instead):", str(e)[:200], flush=True); break
        print("instagram container status", code, flush=True)
        if code == "FINISHED": break
        if code == "ERROR": raise RuntimeError("instagram processing failed (container ERROR)")
        time.sleep(10)
    return str(cid)


def ig_publish(cid, ig):
    """Step 2, at the slot: publish the ready container (a few seconds)."""
    from composio_mcp import MCP
    mcp = MCP()
    for i in range(3):   # if it is somehow still processing, Composio waits up to 300 s per try
        try:
            p = composio(mcp, "INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH", {"ig_user_id": ig, "creation_id": cid, "max_wait_seconds": 300, "poll_interval_seconds": 5})
            break
        except RuntimeError as e:
            print("publish try", i + 1, "failed:", str(e)[:300], flush=True)
            if i == 2 or "processing failed" in str(e): raise
    mid = find(p, "id", "media_id")
    try:   # read it back: confirms the post and shows how the caption rendered
        g = composio(mcp, "INSTAGRAM_GET_IG_MEDIA", {"ig_media_id": str(mid), "fields": "id,caption,permalink,timestamp"})
        print("permalink", find(g, "permalink"), "| at", find(g, "timestamp"), "| caption starts:", " ".join(str(find(g, "caption"))[:80].split()), flush=True)
    except Exception as e: print("read-back skipped:", e)
    return mid


def post_composio(url, caption, ig):
    return ig_publish(ig_prepare(url, caption, ig), ig)


def post_facebook(url, caption, page, at=None):
    """Same reel as a Facebook Page Reel (env FB_PAGE_ID, COMPOSIO_FB_ACCOUNT). With `at` (unix time) Facebook publishes it itself at that second."""
    from composio_mcp import MCP
    acct = os.environ.get("COMPOSIO_FB_ACCOUNT")
    if not acct: raise RuntimeError("COMPOSIO_FB_ACCOUNT is not set: refusing to post")
    args = {"page_id": page, "file_url": url, "description": caption, "video_state": "PUBLISHED"}
    if at: args.update(video_state="SCHEDULED", scheduled_publish_time=int(at))
    r = composio(MCP(), "FACEBOOK_PUBLISH_PAGE_REEL", args, acct)
    vid = find(r, "video_id", "id", "post_id"); print("facebook reel", vid, "scheduled" if at else "published", flush=True)
    if not vid: raise RuntimeError(f"no facebook video id: {json.dumps(r)[:600]}")
    return vid


def post_graph(url, caption, ig):
    tok = os.environ["IG_ACCESS_TOKEN"]; G = "https://graph.instagram.com/v21.0"
    c = http("POST", f"{G}/{ig}/media?access_token={tok}", {"media_type": "REELS", "video_url": url, "caption": caption, "share_to_feed": True})
    cid = c["id"]
    for _ in range(60):   # wait for Instagram to finish processing the video
        st = http("GET", f"{G}/{cid}?fields=status_code,status&access_token={tok}")
        print("status", st.get("status_code"), flush=True)
        if st.get("status_code") == "FINISHED": break
        if st.get("status_code") == "ERROR": raise RuntimeError(f"processing failed: {st}")
        time.sleep(10)
    return http("POST", f"{G}/{ig}/media_publish?access_token={tok}", {"creation_id": cid})["id"]


def ist(t): return time.strftime("%H:%M:%S IST", time.gmtime(t + 19800))


def wait_until(at):
    while (d := at - time.time()) > 0: time.sleep(min(d, 20))


def main(story, url):
    """Prepare everything before the slot, then go live on all platforms at exactly POST_AT (unix time; blank = now)."""
    post = json.loads((story / "post.json").read_text(encoding="utf-8"))
    for _ in range(40):   # GitHub Pages needs a minute or two to serve a fresh push
        try:
            with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=30) as r:
                if r.status == 200: break
        except Exception: pass
        time.sleep(15)
    else:
        raise RuntimeError(f"video URL never became reachable: {url} (is GitHub Pages on for the gh-pages branch?)")
    caption = post["caption"][:2150]
    at = float(os.environ.get("POST_AT") or 0) or time.time()
    pf = story / "posted.json"
    done = json.loads(pf.read_text(encoding="utf-8")) if pf.exists() else {}
    save = lambda: pf.write_text(json.dumps(done, indent=1), encoding="utf-8")
    errors = []
    ig = os.environ.get("IG_USER_ID")
    ig_on = bool(ig) and not done.get("media_id") and os.environ.get("SKIP_IG") != "1"
    fb_on = bool(os.environ.get("FB_PAGE_ID")) and not done.get("fb_video_id")
    yt_on = False   # no YouTube for History Unboxed (yet)
    composio_ig = bool(os.environ.get("COMPOSIO_API_KEY"))
    print("go-live", ist(at), f"(in {max(0, at - time.time()) / 60:.0f} min)", flush=True)

    # 1) before the slot: upload + process everywhere, nothing public yet
    cid = None
    if ig_on and composio_ig:
        try: cid = done["ig_container"] = ig_prepare(url, caption, ig); save()
        except Exception as e: print("instagram prepare failed (will retry at the slot):", e, flush=True)
    if fb_on and at - time.time() > 15 * 60:   # Facebook schedules 10 min .. 30 days ahead, then publishes at that exact second
        try: done["fb_video_id"] = post_facebook(url, caption, os.environ["FB_PAGE_ID"], at); done["fb_scheduled"] = ist(at); fb_on = False; save()
        except Exception as e: print("facebook schedule failed (will publish at the slot):", e, flush=True)
    yt_pending = done.get("yt_pending")
    if yt_on and not yt_pending:
        import yt
        title, desc, tags = yt.short_meta(post, os.environ.get("SERIES_NAME") or "अनसुनी कथाएँ")
        early = at - time.time() > 60
        try:
            vid = yt.upload(url, title, desc, tags, privacy="private" if early else "public")
            if early: yt_pending = done["yt_pending"] = vid
            else: done["yt_short_id"] = vid; yt_on = False
            save()
        except Exception as e: print("youtube upload failed (will retry at the slot):", e, flush=True)

    # 2) wait for the exact second
    if at > time.time(): print("ready; waiting for", ist(at), flush=True)
    wait_until(at)
    print("GO", ist(time.time()), flush=True)

    # 3) go live on all platforms at once
    def go_ig():
        nonlocal cid
        for attempt in range(3):
            try:
                if not composio_ig: return post_graph(url, caption, ig)
                if not cid: cid = ig_prepare(url, caption, ig)
                return ig_publish(cid, ig)
            except Exception as e:
                print("instagram attempt failed:", e, flush=True); cid = None
                if attempt == 2: raise
                time.sleep(30)

    def go_fb():
        for attempt in range(2):
            try: return post_facebook(url, caption, os.environ["FB_PAGE_ID"])
            except Exception as e:
                print("facebook attempt failed:", e, flush=True)
                if attempt == 1: raise
                time.sleep(30)

    def go_yt():
        import yt
        if yt_pending:   # uploaded early as private: flip it public now
            from composio_mcp import MCP
            for attempt in range(3):
                try:
                    composio(MCP(), "YOUTUBE_UPDATE_VIDEO", {"video_id": yt_pending, "privacy_status": "public"}, os.environ["COMPOSIO_YT_ACCOUNT"]); return yt_pending
                except Exception as e:
                    print("youtube publish attempt failed:", e, flush=True)
                    if attempt == 2: raise
                    time.sleep(20)
        title, desc, tags = yt.short_meta(post, os.environ.get("SERIES_NAME") or "अनसुनी कथाएँ")
        return yt.upload(url, title, desc, tags)

    from concurrent.futures import ThreadPoolExecutor
    jobs = {}
    with ThreadPoolExecutor(3) as ex:
        if ig_on: jobs["instagram"] = ("media_id", ex.submit(go_ig))
        if fb_on: jobs["facebook"] = ("fb_video_id", ex.submit(go_fb))
        if yt_on: jobs["youtube"] = ("yt_short_id", ex.submit(go_yt))
        for name, (key, fut) in jobs.items():
            try: done[key] = fut.result(); print("POSTED", name, done[key], "at", ist(time.time()), flush=True)
            except Exception as e: errors.append(f"{name}: {e}")
    if done.get("fb_video_id") and done.get("fb_scheduled"): print("POSTED facebook", done["fb_video_id"], "(scheduled by Facebook for", done["fb_scheduled"] + ")", flush=True)
    if done.get("yt_short_id"): done.pop("yt_pending", None)
    if done.get("media_id"): done.pop("ig_container", None)
    done.update({"url": url, "time": time.strftime("%Y-%m-%d %H:%M")})
    save()
    if errors: raise RuntimeError(" | ".join(e[:300] for e in errors))


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2])
