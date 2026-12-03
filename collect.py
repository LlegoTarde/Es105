#!/usr/bin/env python3
"""Descarga los datos públicos del mundo y los acumula en data/history.json."""
import json, os, time, urllib.request
from urllib.parse import unquote_plus

WORLD = "es105"
BASE = f"https://{WORLD}.guerrastribales.es/map/"
OUT = "data/history.json"
MAX_CONQUERS = 20000


def get(name):
    req = urllib.request.Request(BASE + name, headers={"User-Agent": "twstats-archive/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        text = r.read().decode("utf-8", "replace")
    return [l.split(",") for l in text.splitlines() if l.strip()]


def kills(name):
    # rank,id,score
    try:
        return {r[1]: int(r[2]) for r in get(name)}
    except Exception:
        return {}


def main():
    now = int(time.time())
    db = {"world": WORLD, "t": [], "players": {}, "tribes": {}, "conquers": []}
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as f:
            db = json.load(f)

    db["t"].append(now)
    ti = len(db["t"]) - 1

    oda = kills("kill_att.txt")
    odd = kills("kill_def.txt")

    # player.txt: id,name,ally,villages,points,rank
    for r in get("player.txt"):
        pid, name, ally, vil, pts, rank = r[:6]
        p = db["players"].setdefault(pid, {"n": "", "a": "0", "s": []})
        p["n"] = unquote_plus(name)
        p["a"] = ally
        p["s"].append([ti, int(pts), int(vil), int(rank), oda.get(pid, 0), odd.get(pid, 0)])

    # ally.txt: id,name,tag,members,villages,points,all_points,rank
    for r in get("ally.txt"):
        aid, name, tag, mem, vil, pts, allpts, rank = r[:8]
        a = db["tribes"].setdefault(aid, {"n": "", "tag": "", "s": []})
        a["n"] = unquote_plus(name)
        a["tag"] = unquote_plus(tag)
        a["s"].append([ti, int(allpts), int(vil), int(rank), int(mem)])

    # conquer.txt: village_id,timestamp,new_owner,old_owner
    seen = {(c[0], c[1]) for c in db["conquers"]}
    try:
        for r in get("conquer.txt"):
            v, ts, new, old = r[:4]
            if (v, int(ts)) not in seen:
                db["conquers"].append([v, int(ts), new, old])
        db["conquers"] = sorted(db["conquers"], key=lambda c: c[1])[-MAX_CONQUERS:]
    except Exception:
        pass

    os.makedirs("data", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(db, f, separators=(",", ":"), ensure_ascii=False)
    print("OK", len(db["players"]), "jugadores,", len(db["t"]), "capturas")


if __name__ == "__main__":
    main()
