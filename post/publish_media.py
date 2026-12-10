"""Put finished reels on the repo's gh-pages branch so Instagram and Facebook can fetch them from direct, public .mp4 URLs.
Keeps only the newest KEEP videos in a single force-pushed commit, so the repo never grows.
Usage: python post/publish_media.py episodes/<id> [episodes/<id> ...]   -> prints one public URL per episode (and writes it into post.json)
"""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

KEEP = 14                       # 3+ days of 4 reels
repo = os.environ["GITHUB_REPOSITORY"]; owner, name = repo.split("/")
remote = f"https://x-access-token:{os.environ['GITHUB_TOKEN']}@github.com/{repo}.git"
tmp = Path(tempfile.mkdtemp())
def git(*a, cwd=tmp): subprocess.run(["git", *a], cwd=cwd, check=True)
if subprocess.run(["git", "clone", "--depth", "1", "--branch", "gh-pages", remote, str(tmp)]).returncode != 0:
    shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(); git("init"); git("checkout", "-b", "gh-pages")
media = tmp / "media"; media.mkdir(exist_ok=True)
urls = {}
for d in map(Path, sys.argv[1:]):
    post = json.loads((d / "post.json").read_text(encoding="utf-8"))
    shutil.copy(d / "reel_post.mp4", media / f"{post['id']}.mp4")
    urls[d] = f"https://{owner}.github.io/{name}/media/{post['id']}.mp4"
vids = sorted(media.glob("*.mp4"), key=lambda p: p.stat().st_mtime)
for old in vids[:-KEEP]: old.unlink()
(tmp / ".nojekyll").write_text("")
(tmp / "index.html").write_text("<!doctype html><title>History Unboxed media</title>")
git("config", "user.name", "reel-bot"); git("config", "user.email", "reel-bot@users.noreply.github.com")
git("checkout", "--orphan", "fresh"); git("add", "-A"); git("commit", "-m", "media " + " ".join(p.name for p in urls))
git("push", "-f", remote, "fresh:gh-pages")
for d, url in urls.items():
    post = json.loads((d / "post.json").read_text(encoding="utf-8")); post["url"] = url
    (d / "post.json").write_text(json.dumps(post, ensure_ascii=False, indent=1), encoding="utf-8")
    print(url)
