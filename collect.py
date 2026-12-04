#!/usr/bin/env python3
"""Descarga los datos publicos del mundo y los acumula en data/datos.json."""
import json, os, re, time, urllib.request
from urllib.parse import unquote_plus

WORLD = "es105"
BASE = f"https://{WORLD}.guerrastribales.es/map/"
OUT = "data/datos.json"
VIL = "data/aldeas.json"
MAX_CONQUERS = 30000


def get(name):
    req = urllib.request.Request(BASE + name, headers={"User-Agent": "twstats-archive/1.0"})
    with urllib.request.urlopen(req, timeout=90) as r:
        text = r.read().decode("utf-8", "replace")
    return [l.split(",") for l in text.splitlines() if l.strip()]


def kills(name):
    try:
        return {r[1]: int(r[2]) for r in get(name)}
    except Exception:
        return {}


def main():
    os.makedirs("data", exist_ok=True)
    now = int(time.time())
    db = {"world": WORLD, "t": [], "players": {}, "tribes": {}, "conquers": []}
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as f:
            db = json.load(f)
    db["t"].append(now)
    ti = len(db["t"]) - 1

    oda, odd, oall = kills("kill_att.txt"), kills("kill_def.txt"), kills("kill_all.txt")
    toda, todd, tall = kills("kill_att_tribe.txt"), kills("kill_def_tribe.txt"), kills("kill_all_tribe.txt")
    osup, tsup = kills("kill_sup.txt"), kills("kill_sup_tribe.txt")
    seen_p, seen_t = set(), set()

    # player.txt: id,name,ally,villages,points,rank
    for r in get("player.txt"):
        pid, name, ally, vil, pts, rank = r[:6]
        p = db["players"].setdefault(pid, {"n": "", "a": ally, "r": 0, "s": [], "h": []})
        if p["a"] != ally:
            p["h"].append([ti, p["a"], ally])
        p["n"], p["a"], p["r"] = unquote_plus(name), ally, int(rank)
        row = [ti, int(pts), int(vil), oda.get(pid, 0), odd.get(pid, 0), oall.get(pid, 0), osup.get(pid, 0)]
        p["c"] = ti
        seen_p.add(pid)
        if not p["s"] or p["s"][-1][1:] != row[1:]:
            p["s"].append(row)

    # ally.txt: id,name,tag,members,villages,points,all_points,rank
    for r in get("ally.txt"):
        aid, name, tag, mem, vil, pts, allpts, rank = r[:8]
        a = db["tribes"].setdefault(aid, {"n": "", "tag": "", "r": 0, "s": []})
        a["n"], a["tag"], a["r"] = unquote_plus(name), unquote_plus(tag), int(rank)
        row = [ti, int(allpts), int(vil), int(mem), toda.get(aid, 0), todd.get(aid, 0), tall.get(aid, 0), tsup.get(aid, 0)]
        a["c"] = ti
        seen_t.add(aid)
        if not a["s"] or a["s"][-1][1:] != row[1:]:
            a["s"].append(row)

    # los que ya no aparecen quedan archivados (c = ultima captura en que estaban)
    for k, p in db["players"].items():
        if k not in seen_p:
            p.setdefault("c", ti - 1)
    for k, a in db["tribes"].items():
        if k not in seen_t:
            a.setdefault("c", ti - 1)

    # configuracion del mundo (velocidad)
    try:
        req = urllib.request.Request(f"https://{WORLD}.guerrastribales.es/interface.php?func=get_config", headers={"User-Agent": "twstats-archive/1.0"})
        xml = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
        db["cfg"] = {"speed": float(re.search(r"<speed>([\d.]+)", xml).group(1)), "unit": float(re.search(r"<unit_speed>([\d.]+)", xml).group(1))}
    except Exception as e:
        print("config:", e)

    # conquer.txt: village_id,timestamp,new_owner,old_owner
    seen = {(c[0], c[1]) for c in db["conquers"]}
    try:
        for r in get("conquer.txt"):
            v, ts, new, old = r[:4]
            if (v, int(ts)) not in seen:
                db["conquers"].append([v, int(ts), new, old])
        db["conquers"] = sorted(db["conquers"], key=lambda c: c[1])[-MAX_CONQUERS:]
    except Exception as e:
        print("conquer.txt:", e)

    # pueblos: puntos de cada pueblo en cada captura (solo si cambian)
    dv = db.setdefault("v", {})
    try:
        for r in get("village.txt"):
            vid, name, x, y, owner, pts = r[0], unquote_plus(r[1]), int(r[2]), int(r[3]), r[4], int(r[5])
            v = dv.setdefault(vid, {"n": name, "x": x, "y": y, "o": owner, "s": []})
            v["n"], v["o"] = name, owner
            if not v["s"] or v["s"][-1][1] != pts:
                v["s"].append([ti, pts])
    except Exception as e:
        print("village.txt:", e)

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(db, f, separators=(",", ":"), ensure_ascii=False)
    print("OK", len(db["players"]), "jugadores,", len(db["t"]), "capturas")


if __name__ == "__main__":
    main()
