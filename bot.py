"""Usage: python bot.py build | publish | refresh-token | notify "text" """
import json, math, os, random, re, sys, time
from datetime import datetime, timezone
from pathlib import Path
import requests
import config, media
from quotes import BANK

STATE, BUILD = Path("state.json"), Path("build")
METRICS = "views,reach,likes,comments,saved,shares"

def load():
    return json.loads(STATE.read_text())

def save(state):
    STATE.write_text(json.dumps(state, indent=1, ensure_ascii=False))

def token():
    return os.environ["IG_TOKEN"]

def ig(method, path, **params):
    params["access_token"] = token()
    kw = {"params": params} if method == "GET" else {"data": params}
    r = requests.request(method, f"{config.API}/{path}", timeout=60, **kw)
    if not r.ok:  # never print the URL: it holds the token
        raise RuntimeError(f"Instagram error {r.status_code}: {r.text[:400]}")
    return r.json()

def notify(text, link=None):
    topic = os.environ.get("NTFY_TOPIC")
    if not topic:
        return
    headers = {"Title": "Dragon bot"}
    if link:
        headers["Click"] = link
    try:
        requests.post(f"https://ntfy.sh/{topic}", data=text.encode(), headers=headers, timeout=30)
    except requests.RequestException:
        print("Notification failed")

# ---------- learning ----------
def learn(state):
    """Read results for recent posts."""
    now = time.time()
    for p in state["posts"]:
        if not p.get("id") or now - p["time"] > 14 * 86400:
            continue
        try:
            data = ig("GET", f"{p['id']}/insights", metric=METRICS)["data"]
            p["stats"] = {m["name"]: m["values"][0]["value"] for m in data}
        except Exception as e:
            print("Could not read stats:", e)

def score(stats):
    views = stats.get("views", 0)
    actions = (stats.get("likes", 0) + 3 * stats.get("comments", 0)
               + 3 * stats.get("saved", 0) + 4 * stats.get("shares", 0))
    # reach matters most; the reaction rate is smoothed so 1 like on 3 views can't win
    return math.log1p(views) + 10 * actions / (views + 50)

def rated(state):
    """Posts at least a day old, so new ones are not judged too early."""
    return [p for p in state["posts"] if "stats" in p and time.time() - p["time"] > 86400]

def choose(state, key, options):
    posts = rated(state)
    if len(posts) < 8 or random.random() < 0.2:  # keep experimenting
        counts = {o: sum(p.get(key) == o for p in state["posts"]) for o in options}
        return random.choice([o for o in options if counts[o] == min(counts.values())])
    overall = sum(score(p["stats"]) for p in posts) / len(posts)
    def sample(o):
        s = [score(p["stats"]) for p in posts if p.get(key) == o]
        mean = (sum(s) + 3 * overall) / (len(s) + 3)
        return random.gauss(mean, 1 / math.sqrt(len(s) + 1))
    return max(options, key=sample)

# ---------- quotes ----------
def safe(q):
    words = set(re.findall(r"[a-z]+", q.lower()))
    return (10 <= len(q) <= 110 and not words & set(config.BLOCKED)
            and not words & {w + "s" for w in config.BLOCKED}
            and not re.search(r"[#@]|http|\d{5}", q))

def gemini(prompt):
    r = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{config.GEMINI_MODEL}:generateContent",
        headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]}, timeout=90,
        json={"contents": [{"parts": [{"text": prompt}]}],
              "generationConfig": {"responseMimeType": "application/json"}})
    r.raise_for_status()
    return json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])

def new_quote(state, theme):
    used = {p["quote"].lower() for p in state["posts"]}
    if os.environ.get("GEMINI_API_KEY"):
        ranked = sorted(rated(state), key=lambda p: score(p["stats"]))
        best = [p["quote"] for p in ranked[-8:]]
        worst = [p["quote"] for p in ranked[:5]] if len(ranked) > 15 else []
        try:
            ideas = gemini(
                "Write 8 original one-line quotes (under 90 characters) spoken by a relaxed, "
                f"unbothered cartoon dragon on a beach. Use plain everyday English that makes sense "
                "at first read, with no office jargon or wordplay. Theme: {config.THEMES[theme]}. "
                "Family friendly. Nothing about religion, caste, politics, nations, real people, "
                "brands, gender, bodies, violence, self-harm, drugs or sex. No existing quotes. "
                f"Audience liked: {best}. Audience ignored: {worst}. "
                "Return a JSON array of strings, best first.")
            ideas = [q for q in ideas if isinstance(q, str) and safe(q) and q.lower() not in used]
            if ideas:
                ok = gemini(
                    "You are a strict content reviewer for a public page in India. Return a JSON "
                    "array holding only the lines below that could not offend any group or person "
                    "and carry no legal risk. Copy them exactly.\n" + json.dumps(ideas))
                for q in ideas:
                    if q in ok:
                        return q
        except Exception as e:
            print("Gemini failed, using the starter quotes:", type(e).__name__)
    pool = [q for q in BANK[theme] if q.lower() not in used]
    pool = pool or [q for qs in BANK.values() for q in qs if q.lower() not in used]
    if not pool:
        raise RuntimeError("All starter quotes are used. Add a Gemini key or more quotes.")
    return random.choice(pool)

def own_quote(state):
    used = {p["quote"].lower() for p in state["posts"]}
    for line in Path("my_quotes.txt").read_text(encoding="utf-8-sig").splitlines():
        q = line.strip()
        if q and not q.startswith("#") and q.lower() not in used:
            return q

# ---------- commands ----------
def build():
    state = load()
    if os.environ.get("IG_TOKEN"):
        learn(state)
        save(state)
    mine = own_quote(state)
    tracks = sorted(str(f) for f in Path("music").glob("*")
                    if f.suffix.lower() in (".mp3", ".m4a", ".wav"))
    pick = {"theme": "mine" if mine else choose(state, "theme", list(config.THEMES)),
            "mood": choose(state, "mood", tracks or config.MOODS),
            "style": choose(state, "style", config.STYLES),
            "tags": choose(state, "tags", list(config.TAGS))}
    pick["quote"] = mine or new_quote(state, pick["theme"])
    pick["file"] = f"dragon-{datetime.now(timezone.utc):%Y%m%d-%H%M%S}.mp4"
    (BUILD / "site").mkdir(parents=True, exist_ok=True)
    frame, sound = str(BUILD / "frame.png"), str(BUILD / "music.wav")
    media.draw_frame(pick["quote"], pick["style"], config.HANDLE, frame)
    if pick["mood"] in tracks:
        sound = pick["mood"]
    else:
        media.music(pick["mood"], random.randrange(10**9), sound)
    media.video(frame, sound, str(BUILD / "site" / pick["file"]))
    (BUILD / "pick.json").write_text(json.dumps(pick))
    print(pick)

def publish():
    state = load()
    pick = json.loads((BUILD / "pick.json").read_text())
    url = os.environ["SITE_URL"].rstrip("/") + "/" + pick["file"]
    for _ in range(30):
        if requests.head(url, timeout=30).status_code == 200:
            break
        time.sleep(10)
    else:
        raise RuntimeError("Video did not appear online")
    user = ig("GET", "me", fields="user_id")["user_id"]
    box = ig("POST", f"{user}/media", media_type="REELS", video_url=url, share_to_feed="true",
             caption=f"{pick['quote']} 🐉\n\n{config.TAGS[pick['tags']]}")["id"]
    for _ in range(40):
        status = ig("GET", box, fields="status_code")["status_code"]
        if status == "FINISHED":
            break
        if status in ("ERROR", "EXPIRED"):
            raise RuntimeError("Instagram rejected the video")
        time.sleep(15)
    else:
        raise RuntimeError("Instagram took too long to process the video")
    media_id = ig("POST", f"{user}/media_publish", creation_id=box)["id"]
    pick.update(id=media_id, time=time.time())
    state["posts"].append(pick)
    save(state)  # record first, so a later error cannot cause a repeat
    try:
        link = ig("GET", media_id, fields="permalink").get("permalink")
    except Exception:
        link = None
    notify(f"Posted: {pick['quote']}", link)

def refresh_token():
    r = requests.get("https://graph.instagram.com/refresh_access_token",
                     params={"grant_type": "ig_refresh_token", "access_token": token()}, timeout=60)
    if not r.ok:
        raise RuntimeError(f"Token refresh failed: {r.status_code}")
    Path("new_token.txt").write_text(r.json()["access_token"])

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "notify":
        notify(sys.argv[2])
    else:
        {"build": build, "publish": publish, "refresh-token": refresh_token}[cmd]()
