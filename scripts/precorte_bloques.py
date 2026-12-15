#!/usr/bin/env python3
"""Pre-corte con criterio de realización (reglas "montaje_bloques" de estilo.md, 2026-12-15):

  1. Bloques narrativos de 3-4 cortes con escala de plano: entrada (gente llegando / lugar) → DJ (mismo DJ, de abierto a
     detalle o al revés) → público (3-4 planos seguidos) → siguiente DJ → ... Nunca sujetos sueltos mezclados.
  2. Match-on-action / barridos: flujo óptico (FFmpeg → frames 72 px → OpenCV Farneback) por clip; los cortes caen en
     el pico de los barridos (whip pans, paneos, caídas). La toma que sale termina en el pico de su barrido y la que
     entra arranca en un barrido de dirección parecida.
  3. Ritmo picadito: cortes de 0,4-1,1 s (ráfagas de 0,24-0,6 s en el drop) sobre los transientes REALES del audio que
     está en A1 del timeline (librosa onset strength sobre el tramo exacto que usa el clip de A1).

Entrada: <dir>/00_ANALISIS_GEMINI/curacion.json (de curar_video_gemini.py). Caché de movimiento en
00_ANALISIS_GEMINI/motion/. Arma en una pista de video NUEVA del timeline (nunca toca pistas existentes ni bins; los
clips se buscan en el Media Pool por ruta y solo si faltan se importan en un bin nuevo "Pre-corte").
Duración = exactamente la del clip de A1. AppendToTimeline usa endFrame EXCLUSIVO (Resolve 19/20).

  python3 precorte_bloques.py --dir "<carpeta>" [--timeline "Timeline 1"] [--min-score 6] [--dry-run] [--seed 7]
Imprime solo un resumen corto; el plan completo queda en 00_ANALISIS_GEMINI/montaje_bloques[_vN].json.
"""
import argparse, json, os, re, subprocess, sys
from datetime import datetime
import numpy as np

sys.path.append("/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting/Modules")
SCALE = {"gran plano general": 0, "plano general": 0, "cenital/aereo": 0, "plano medio": 1, "primer plano": 2,
         "plano detalle": 3, "insert/marca": 3}
TL_FPS = 25.0
W, H = 72, 128


# ---------------------------------------------------------------- audio (A1)
def onsets_from_a1(path, start_s, dur_s, fps):
    import librosa
    y, sr = librosa.load(path, sr=22050, mono=True, offset=start_s, duration=dur_s)
    hop = 256
    env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
    on = librosa.onset.onset_detect(onset_envelope=env, sr=sr, hop_length=hop, backtrack=False, units="frames")
    t = librosa.frames_to_time(on, sr=sr, hop_length=hop)
    s = env[on] / (env.max() or 1)
    tempo, beats = librosa.beat.beat_track(onset_envelope=env, sr=sr, hop_length=hop)
    rms = librosa.feature.rms(y=y, hop_length=hop)[0]
    rt = librosa.frames_to_time(np.arange(len(rms)), sr=sr, hop_length=hop)
    # drop = ventana de 6 s con más energía (RMS) en la segunda mitad o donde sea máxima
    win = max(1, int(6 / (hop / sr)))
    cs = np.convolve(rms, np.ones(win) / win, mode="valid")
    d0 = float(rt[int(np.argmax(cs))]) if len(cs) else dur_s * 0.5
    return [(round(float(a) * fps) / fps, float(b)) for a, b in zip(t, s)], float(np.atleast_1d(tempo)[0]), (d0, d0 + 6)


def cut_grid(onsets, total_s, drop, fps):
    """Cortes sobre transientes: 0,4-1,1 s; en el drop 0,24-0,6 s. Prefiere el transiente más fuerte cerca del largo ideal."""
    cuts, t = [0.0], 0.0
    while True:
        indrop = drop[0] <= t < drop[1]
        lo, hi, ideal = (0.24, 0.6, 0.4) if indrop else (0.4, 1.1, 0.7)
        if total_s - t <= hi + lo * 0.5:
            break
        cand = [(o, s) for o, s in onsets if t + lo <= o <= t + hi]
        if cand:
            o = max(cand, key=lambda c: c[1] - 0.6 * abs(c[0] - t - ideal))[0]
        else:
            o = round((t + ideal) * fps) / fps
        cuts.append(o)
        t = o
    cuts.append(total_s)
    return cuts


# ---------------------------------------------------------------- movimiento
def motion(path, cache):
    if os.path.exists(cache):
        return json.load(open(cache))
    import cv2
    p = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "videotoolbox", "-i", path, "-an", "-vf",
                        f"fps={TL_FPS},scale={W}:{H},format=gray", "-f", "rawvideo", "-"], capture_output=True)
    fr = np.frombuffer(p.stdout, np.uint8)
    n = len(fr) // (W * H)
    fr = fr[: n * W * H].reshape(n, H, W)
    dx, dy = [0.0], [0.0]
    for i in range(1, n):
        f = cv2.calcOpticalFlowFarneback(fr[i - 1], fr[i], None, 0.5, 2, 9, 2, 5, 1.1, 0)
        dx.append(float(np.median(f[..., 0]))); dy.append(float(np.median(f[..., 1])))
    mag = np.hypot(dx, dy)
    thr = max(1.6, float(np.median(mag)) * 3)
    ev = []
    for i in range(2, n - 2):
        if mag[i] >= thr and mag[i] == mag[i - 2:i + 3].max():
            ev.append([round(i / TL_FPS, 2), round(dx[i], 2), round(dy[i], 2), round(float(mag[i]), 2)])
    out = {"n": n, "whips": ev, "mag": [round(float(m), 2) for m in mag]}
    json.dump(out, open(cache, "w"))
    return out


def cos(a, b):
    na, nb = np.hypot(*a), np.hypot(*b)
    return 0.0 if not na or not nb else (a[0] * b[0] + a[1] * b[1]) / (na * nb)


# ---------------------------------------------------------------- bloques
def ts(r):
    try:
        return datetime.fromisoformat(r["creation"].replace("Z", "+00:00")).timestamp()
    except Exception:
        return float(re.sub(r"\D", "", r["rel"]) or 0)


def dj_sets(rows):
    """DJ clips en orden cronológico, cortados en 'sets' cuando hay >12 min o >=4 clips de otra cosa en el medio."""
    allr = sorted(rows, key=ts)
    sets, cur, gap, last = [], [], 0, None
    for r in allr:
        if r["categoria"] != "DJ":
            gap += 1
            continue
        if cur and (gap >= 4 or ts(r) - ts(last) > 720):
            sets.append(cur); cur = []
        cur.append(r); gap = 0; last = r
    if cur:
        sets.append(cur)
    merged = []  # un set con <3 clips no alcanza para escalar plano: se une al vecino anterior
    for st in sets:
        if merged and (len(st) < 3 or len(merged[-1]) < 3):
            merged[-1] += st
        else:
            merged.append(st)
    return merged


def by_scale(clips, n, reverse):
    """Un clip por escala de plano primero (abierto→detalle o al revés), después completa con los mejores."""
    pool = sorted(clips, key=lambda r: -r["score"])
    pick, seen = [], set()
    for r in pool:
        sc = SCALE.get(r["tipo_plano"], 1)
        if sc not in seen:
            pick.append(r); seen.add(sc)
    for r in pool:
        if len(pick) >= n: break
        if r not in pick: pick.append(r)
    pick = pick[:n]
    if len(pick) < 3:
        pick = (pick * 3)[:3]
    return sorted(pick, key=lambda r: SCALE.get(r["tipo_plano"], 1), reverse=reverse)


def plan_blocks(n_shots, rows, drop_idx):
    dj = dj_sets(rows)
    pub = sorted([r for r in rows if r["categoria"] == "publico"], key=lambda r: (-r["score"], -r["energia"]))
    ent = sorted([r for r in rows if r["rol_narrativo"] == "apertura" or r["categoria"] in ("lugar", "marca", "general")
                  or (r["categoria"] == "publico" and SCALE.get(r["tipo_plano"], 1) == 0)],
                 key=lambda r: (-(r["rol_narrativo"] == "apertura"), -r["score"]))
    ent = sorted(ent[:3], key=lambda r: SCALE.get(r["tipo_plano"], 1))  # la entrada abre en plano abierto
    blocks, k, pk, flip = [("entrada", ent)], 0, 0, False
    used_pub = set(id(r) for r in ent[:3])
    while sum(len(b[1]) for b in blocks) < n_shots:
        if dj:
            s = dj[k % len(dj)]; k += 1
            # 3-4 planos con escala creciente (abierto→detalle) o decreciente, alternando por bloque
            s = by_scale(s, 4 if len(s) >= 4 else 3, flip)
            flip = not flip
            blocks.append((f"DJ set {(k - 1) % len(dj) + 1}", s))
        nb = 4 if sum(len(b[1]) for b in blocks) >= drop_idx else 3
        pb = [r for r in pub if id(r) not in used_pub][:nb] or pub[pk:pk + nb]
        pk += nb
        used_pub.update(id(r) for r in pb)
        if len(used_pub) >= len(pub):
            used_pub = set()
        blocks.append(("público", pb))
    seq = [(name, r) for name, rs in blocks for r in rs][:n_shots]
    # un bloque final de <3 tomas no es bloque: esas tomas pasan a público y extienden el bloque anterior
    tail = len(seq) - next(i for i in range(len(seq) - 1, -1, -1) if i == 0 or seq[i - 1][0] != seq[-1][0])
    if 0 < tail < 3 and len(seq) > tail:
        pool = [r for r in pub if r not in [x for _, x in seq[-12:]]] or pub
        name = seq[-tail - 1][0] if seq[-tail - 1][0] == "público" else "público"
        seq = seq[:-tail] + [(name, r) for r in pool[:tail]]
    return seq


# ---------------------------------------------------------------- tramos con match-on-action
def choose_ranges(seq, lens_f, mot):
    used = {}  # rel -> list of (a,b) seconds
    out, prev_dir = [], None

    def free(rel, a, b):
        return all(b <= x or a >= y for x, y in used.get(rel, []))

    for i, ((blk, r), nf) in enumerate(zip(seq, lens_f)):
        L, dur, m = nf / TL_FPS, r["dur"], mot[r["rel"]]
        whips = m["whips"]
        best = None
        # entrada: arrancar en un barrido de dirección parecida a la salida anterior (match-on-action)
        if prev_dir is not None:
            for t, dx, dy, mg in whips:
                a = max(0.0, t - 2 / TL_FPS)
                if a + L <= dur and free(r["rel"], a, a + L) and cos(prev_dir, (dx, dy)) > 0.4:
                    sc = cos(prev_dir, (dx, dy)) + mg / 10
                    if not best or sc > best[0]:
                        best = (sc, a, "entra_en_barrido")
        # salida: terminar justo en el pico de un barrido propio (el corte cae sobre el movimiento)
        if not best:
            for t, dx, dy, mg in whips:
                a = t - L
                if a >= 0 and free(r["rel"], a, t):
                    sc = mg / 10 - abs(a - r["in_s"]) / max(dur, 1) * 0.5
                    if not best or sc > best[0]:
                        best = (sc, a, "sale_en_barrido")
        if not best:  # tramo recomendado por Gemini (o el siguiente libre)
            a = min(r["in_s"], max(0.0, dur - L))
            step = 0.0
            while not free(r["rel"], a, a + L) and step < dur:
                step += L
                a = (r["in_s"] + step) % max(0.01, dur - L)
            best = (0, a, "tramo_gemini")
        a = round(best[1] * TL_FPS) / TL_FPS
        used.setdefault(r["rel"], []).append((a, a + L))
        # dirección del movimiento al final de la toma (para que la siguiente empate)
        e = min(m["n"] - 1, int(round((a + L) * TL_FPS)))
        near = [w for w in whips if abs(w[0] - (a + L)) <= 0.16]
        prev_dir = (near[0][1], near[0][2]) if near else None
        out.append({"n": i + 1, "bloque": blk, "clip": r["rel"], "path": r["path"], "plano": r["tipo_plano"],
                    "in_s": a, "frames": nf, "corte": best[2], "rot": r["rotacion"], "src_fps": r["fps"],
                    "sale_con_barrido": bool(near), "mag_corte": m["mag"][e] if m["mag"] else 0})
    return out


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--timeline", default="Timeline 1")
    ap.add_argument("--min-score", type=float, default=6.0)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    adir = os.path.join(a.dir, "00_ANALISIS_GEMINI")
    rows = [r for r in json.load(open(os.path.join(adir, "curacion.json"), encoding="utf-8"))["clips"]
            if r["usable"] and r["score"] >= a.min_score and r["categoria"] != "backstage"]

    import DaVinciResolveScript as dvr
    p = dvr.scriptapp("Resolve").GetProjectManager().GetCurrentProject()
    mp = p.GetMediaPool()
    tl = next(t for t in (p.GetTimelineByIndex(i) for i in range(1, p.GetTimelineCount() + 1)) if t.GetName() == a.timeline)
    fps = float(tl.GetSetting("timelineFrameRate"))
    a1 = tl.GetItemListInTrack("audio", 1)
    assert len(a1) == 1, "A1 debe tener un solo clip (el tema)"
    REC0, TOTAL = a1[0].GetStart(), a1[0].GetDuration()
    song = a1[0].GetMediaPoolItem().GetClipProperty("File Path")
    onsets, tempo, drop = onsets_from_a1(song, a1[0].GetLeftOffset() / fps, TOTAL / fps, fps)
    cuts = cut_grid(onsets, TOTAL / fps, drop, fps)
    fr = [round(c * fps) for c in cuts]
    lens_f = [b - a_ for a_, b in zip(fr, fr[1:])]
    drop_idx = next((i for i, c in enumerate(cuts) if c >= drop[0]), len(cuts))

    seq = plan_blocks(len(lens_f), rows, drop_idx)
    mdir = os.path.join(adir, "motion"); os.makedirs(mdir, exist_ok=True)
    mot = {}
    for r in {r["rel"]: r for _, r in seq}.values():
        mot[r["rel"]] = motion(r["path"], os.path.join(mdir, re.sub(r"[^\w.-]", "_", r["rel"]) + ".json"))
    shots = choose_ranges(seq, lens_f, mot)
    assert sum(s["frames"] for s in shots) == TOTAL

    k, base = 1, os.path.join(adir, "montaje_bloques")
    path = base + ".json"
    while os.path.exists(path):
        k += 1; path = f"{base}_v{k}.json"
    summ = {"frames": TOTAL, "tomas": len(shots), "bpm": round(tempo, 1), "drop_s": [round(drop[0], 2), round(drop[1], 2)],
            "dur_media_s": round(TOTAL / fps / len(shots), 2), "min_max_s": [round(min(lens_f) / fps, 2), round(max(lens_f) / fps, 2)],
            "bloques": [], "cortes": {}}
    for s in shots:
        if not summ["bloques"] or summ["bloques"][-1][0] != s["bloque"] or s["n"] == 1:
            summ["bloques"].append([s["bloque"], 0])
        summ["bloques"][-1][1] += 1
        summ["cortes"][s["corte"]] = summ["cortes"].get(s["corte"], 0) + 1
    summ["rotar"] = sorted({s["clip"] for s in shots if s["rot"] != "none"})
    json.dump({"resumen": summ, "tomas": shots}, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    summ["plan"] = path
    if a.dry_run:
        summ["bloques"] = " → ".join(f"{b}×{n}" for b, n in summ["bloques"])
        print(json.dumps(summ, ensure_ascii=False)); return

    # --- Resolve: pista nueva, nada existente se toca
    sig = lambda: [(t, i, x.GetStart(), x.GetEnd(), x.GetLeftOffset()) for t in ("video", "audio")
                   for i in range(1, tl.GetTrackCount(t) + 1) for x in (tl.GetItemListInTrack(t, i) or [])]
    before = sig()
    def walk(f):
        for c in f.GetClipList() or []: yield c
        for s in f.GetSubFolderList() or []: yield from walk(s)
    bypath = {os.path.realpath(c.GetClipProperty("File Path") or ""): c for c in walk(mp.GetRootFolder())}
    missing = sorted({s["path"] for s in shots if os.path.realpath(s["path"]) not in bypath})
    if missing:
        root = mp.GetRootFolder(); names = {f.GetName() for f in root.GetSubFolderList()}
        name = next(x for x in ["Pre-corte"] + [f"Pre-corte v{i}" for i in range(2, 50)] if x not in names)
        prev = mp.GetCurrentFolder(); mp.SetCurrentFolder(mp.AddSubFolder(root, name))
        for c in mp.ImportMedia(missing) or []:
            bypath[os.path.realpath(c.GetClipProperty("File Path"))] = c
        mp.SetCurrentFolder(prev)
    p.SetCurrentTimeline(tl)
    assert tl.AddTrack("video"), "no se pudo crear la pista"
    vt = tl.GetTrackCount("video")
    tl.SetTrackName("video", vt, "Pre-corte bloques")
    infos, rec = [], REC0
    for s in shots:
        it = bypath[os.path.realpath(s["path"])]
        sf = float(it.GetClipProperty("FPS") or s["src_fps"])
        s0 = round(s["in_s"] * sf)
        infos.append({"mediaPoolItem": it, "startFrame": s0, "endFrame": s0 + round(s["frames"] * sf / fps),
                      "trackIndex": vt, "recordFrame": rec, "mediaType": 1})
        rec += s["frames"]
    items = mp.AppendToTimeline(infos) or []
    v = tl.GetItemListInTrack("video", vt) or []
    summ.update(pista=f"V{vt}", insertados=len(items), inicio=v[0].GetStart() if v else None,
                fin=v[-1].GetEnd() if v else None, fin_A1=REC0 + TOTAL,
                huecos=sum(1 for x, y in zip(v, v[1:]) if y.GetStart() != x.GetEnd()),
                resto_intacto=[x for x in sig() if x[0] != "video" or x[1] != vt] == before)
    summ["bloques"] = " → ".join(f"{b}×{n}" for b, n in summ["bloques"])
    print(json.dumps(summ, ensure_ascii=False))


if __name__ == "__main__":
    main()
