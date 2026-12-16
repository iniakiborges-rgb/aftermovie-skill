#!/usr/bin/env python3
"""Pre-corte con criterio de realización (estilo.md › "Montaje por bloques", 2026-12-15, refinado v2 el mismo día).

  1. Bloques narrativos de 3-4 cortes con escala de plano: entrada → mismo DJ (abierto→detalle o al revés) → público
     (3-4 seguidos) → siguiente DJ → ...
  2. Barridos QUIRÚRGICOS, no universales (como mucho ~25 % de los cortes, nunca dos seguidos, nunca en las bajadas):
     solo si la toma que sale viene estable y en foco y el barrido es corto (blur de 2-4 cuadros). El corte cae EXACTO
     en el pico del blur: la que sale muestra hasta el cuadro pico; la que entra arranca en su pico y se asienta en
     <=3 cuadros (nada de paneos largos).
  3. Eje / 180°: el lado del sujeto en cuadro (centroide de nitidez) se mantiene dentro del bloque: se penaliza el salto
     izquierda↔derecha. La dirección de mirada no se mide (no hay modelo de pose): el lado en cuadro es la aproximación.
  4. Dinámica musical completa de A1: envolvente de energía (RMS + densidad de transientes) → subidas, drops y bajadas.
     Largo ideal de toma = 1,6 - 1,25·energía (drop ≈0,35 s · medio ≈0,9 s · bajada ≈1,6 s), cortes en transientes reales.
     En las bajadas pesa más la estabilidad: planos largos, quietos, respirados.
  5. Foco, luz y limpieza: métricas locales por cuadro (nitidez Laplaciana, brillo, figura-fondo = nitidez del centro vs
     total, movimiento del sujeto vs de cámara). Se descartan clips blandos, oscuros/quemados o confusos; el In/Out se
     elige deslizando la ventana al tramo más nítido, centrado y expresivo (sujeto moviéndose, cámara quieta), cerca del
     tramo que sugirió Gemini.

Entrada: <dir>/00_ANALISIS_GEMINI/curacion.json (caché de Gemini; este script NO llama a la API). Métricas visuales en
00_ANALISIS_GEMINI/motion/*_v2.json. Arma en una pista de video NUEVA (nunca toca pistas ni bins existentes).
Duración = exactamente la del clip de A1. AppendToTimeline usa endFrame EXCLUSIVO.

  python3 precorte_bloques.py --dir "<carpeta>" [--timeline "Timeline 1"] [--min-score 6] [--track-name X] [--dry-run]
"""
import argparse, collections as C, json, os, re, subprocess, sys
from datetime import datetime
import numpy as np

sys.path.append("/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting/Modules")
SCALE = {"gran plano general": 0, "plano general": 0, "cenital/aereo": 0, "plano medio": 1, "primer plano": 2,
         "plano detalle": 3, "insert/marca": 3}
TL_FPS = 25.0
W, H = 144, 256          # métricas de nitidez/encuadre
FW, FH = 72, 128         # flujo óptico
# Perfil del editor (estilo.md › parámetros › montaje_bloques.perfil_editor). Es el estándar definitivo desde 2026-12-16,
# aprendido de su V1 de UOPA DIC; los valores de abajo son el respaldo si estilo.md no se puede leer.
PERFIL = {"dur_p10": 0.36, "dur_med": 0.6, "dur_p90": 1.2, "dur_ordenada": 0.77, "dur_pendiente_energia": -0.11,
          "whip_share": 0.46, "whip_salida_offset_f": 0, "whip_entrada_offset_f": 1, "cola_audio_f": 5,
          "apertura": ["lugar", "publico", "publico", "marca", "artista", "artista"], "dj_run": [4, 6], "publico_run": [2, 7],
          "cierre_publico_min": 5, "transicion_share": 0.24, "punch_in_share": 0.06, "punch_in_zoom": [1.15, 1.45],
          "rot_costado": -90.0, "rot_zoom": 0.62}
try:
    _s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "estilo.md"), encoding="utf-8").read()
    PERFIL.update(json.loads(re.search(r"```json\n(.*?)\n```", _s, re.S).group(1))["montaje_bloques"].get("perfil_editor", {}))
except Exception:
    pass
WHIP_MAX_SHARE = PERFIL["whip_share"]
WHIP_BLUR_MAX = 4        # cuadros de blur permitidos antes del pico (barrido corto)


# ---------------------------------------------------------------- audio (A1): transientes + energía
def audio_a1(path, start_s, dur_s, fps):
    import librosa
    y, sr = librosa.load(path, sr=22050, mono=True, offset=start_s, duration=dur_s)
    hop = 256
    env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
    on = librosa.onset.onset_detect(onset_envelope=env, sr=sr, hop_length=hop, units="frames")
    t = librosa.frames_to_time(on, sr=sr, hop_length=hop)
    s = env[on] / (env.max() or 1)
    tempo, _ = librosa.beat.beat_track(onset_envelope=env, sr=sr, hop_length=hop)
    rms = librosa.feature.rms(y=y, hop_length=hop)[0]
    n = min(len(rms), len(env))
    k = max(1, int(1.0 * sr / hop))  # 1 s
    sm = lambda v: np.convolve(v[:n], np.ones(k) / k, mode="same")
    e = 0.65 * sm(rms) / (sm(rms).max() or 1) + 0.35 * sm(env) / (sm(env).max() or 1)
    lo, hi = np.percentile(e, 8), np.percentile(e, 92)
    e = np.clip((e - lo) / max(1e-6, hi - lo), 0, 1)
    et = librosa.frames_to_time(np.arange(n), sr=sr, hop_length=hop)
    energy = lambda x: float(np.interp(x, et, e))
    return [(round(float(a) * fps) / fps, float(b)) for a, b in zip(t, s)], float(np.atleast_1d(tempo)[0]), energy


def section(e, slope):
    if e >= 0.7: return "drop"
    if e <= 0.35: return "bajada"
    return "subida" if slope > 0.08 else "medio"


def cut_grid(onsets, total_s, energy, fps):
    """Perfil del editor: picadito PAREJO (mediana 0,6 s, p10-p90 0,36-1,2 s), casi sin depender de la energía;
    corte en el transiente real más fuerte cerca del largo ideal (88 % de sus cortes a <=2 cuadros de uno)."""
    cuts, t = [0.0], 0.0
    lo, hi = PERFIL["dur_p10"], PERFIL["dur_p90"]
    while True:
        ideal = PERFIL["dur_ordenada"] + PERFIL["dur_pendiente_energia"] * energy(t + 0.3)
        ideal = min(hi, max(lo, ideal * 0.85))  # su mediana (0,6) queda bajo su media (0,71): sesgo a corto
        if total_s - t <= hi + lo * 0.5:
            break
        cand = [(o, s) for o, s in onsets if t + lo <= o <= t + hi]
        o = max(cand, key=lambda c: c[1] - 0.8 * abs(c[0] - t - ideal) / ideal)[0] if cand else round((t + ideal) * fps) / fps
        cuts.append(o); t = o
    cuts.append(total_s)
    return cuts

# ---------------------------------------------------------------- métricas visuales por cuadro
def metrics(path, cache):
    if os.path.exists(cache):
        return json.load(open(cache))
    import cv2
    p = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "videotoolbox", "-i", path, "-an", "-vf",
                        f"fps={TL_FPS},scale={W}:{H},format=gray", "-f", "rawvideo", "-"], capture_output=True)
    fr = np.frombuffer(p.stdout, np.uint8)
    n = len(fr) // (W * H)
    fr = fr[: n * W * H].reshape(n, H, W)
    xs = np.linspace(-1, 1, W)[None, :]
    o = {k: [] for k in ("sharp", "fg", "xc", "bright", "dx", "dy", "mag", "subj")}
    prev = None
    for f in fr:
        lap = np.abs(cv2.Laplacian(f, cv2.CV_32F))
        sh = float(lap.var())
        c = lap[H // 4: 3 * H // 4, W // 4: 3 * W // 4]
        o["sharp"].append(round(sh, 1)); o["fg"].append(round(float(c.var()) / (sh or 1), 3))
        wgt = cv2.GaussianBlur(lap, (0, 0), 5)
        o["xc"].append(round(float((wgt * xs).sum() / (wgt.sum() or 1)), 3)); o["bright"].append(round(float(f.mean()), 1))
        sm = cv2.resize(f, (FW, FH), interpolation=cv2.INTER_AREA)
        if prev is None:
            dx = dy = mg = sb = 0.0
        else:
            fl = cv2.calcOpticalFlowFarneback(prev, sm, None, 0.5, 2, 9, 2, 5, 1.1, 0)
            dx, dy = float(np.median(fl[..., 0])), float(np.median(fl[..., 1]))
            mg = float(np.hypot(dx, dy))
            res = np.hypot(fl[..., 0] - dx, fl[..., 1] - dy)  # movimiento del sujeto, sin la cámara
            sb = float(np.percentile(res, 90))
        prev = sm
        for k, v in (("dx", dx), ("dy", dy), ("mag", mg), ("subj", sb)):
            o[k].append(round(v, 2))
    mag = np.array(o["mag"])
    thr = max(1.6, float(np.median(mag)) * 3) if n else 1.6
    ev = []
    for i in range(2, n - 2):
        if mag[i] >= thr and mag[i] == mag[i - 2:i + 3].max():
            b = i
            while b > 0 and mag[b - 1] >= thr * 0.5: b -= 1
            a_ = i
            while a_ < n - 1 and mag[a_ + 1] >= thr * 0.5: a_ += 1
            ev.append({"f": i, "dx": o["dx"][i], "dy": o["dy"][i], "mag": round(float(mag[i]), 2),
                       "blur_antes": i - b, "blur_despues": a_ - i})
    o.update(n=n, thr=round(thr, 2), whips=ev)
    json.dump(o, open(cache, "w"))
    return o


def cos(a, b):
    na, nb = np.hypot(*a), np.hypot(*b)
    return 0.0 if not na or not nb else (a[0] * b[0] + a[1] * b[1]) / (na * nb)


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
    """Perfil del editor: apertura lugar → público×2 → marca → artista×2 → bloque largo del mismo DJ (4-6) → público (2-7,
    con 1-2 insertos de marca) → siguiente DJ … → cierre con un tramo largo de público. Escala libre (casi todo medio)."""
    rng = np.random.default_rng(16)
    by = lambda cat: sorted([r for r in rows if r["categoria"] == cat], key=lambda r: -r["score"])
    pools = {c: by(c) for c in ("lugar", "publico", "marca", "artista", "general", "DJ")}
    pos = C.Counter()

    def take(cat, alt=("publico",)):
        for c in (cat,) + tuple(alt):
            pl = pools.get(c) or []
            if pl:
                r = pl[pos[c] % len(pl)]; pos[c] += 1
                return r
        return None

    seq = []
    for cat in PERFIL["apertura"]:
        r = take(cat, ("general", "publico"))
        if r: seq.append(("apertura", r))
    dj = dj_sets(rows)
    k, pub_blocks = 0, 0
    while len(seq) < n_shots:
        left = n_shots - len(seq)
        if dj and left > PERFIL["cierre_publico_min"] + 2:
            s = sorted(dj[k % len(dj)], key=lambda r: -r["score"])
            n = int(rng.integers(PERFIL["dj_run"][0], PERFIL["dj_run"][1] + 1))
            seq += [(f"DJ set {k % len(dj) + 1}", s[j % len(s)]) for j in range(min(n, left))]
            k += 1
        left = n_shots - len(seq)
        if left <= 0: break
        last = left <= PERFIL["publico_run"][1] + 2 or not dj
        n = left if last else int(rng.integers(PERFIL["publico_run"][0], PERFIL["publico_run"][1] + 1))
        blk = []
        for j in range(n):
            ins = n >= 4 and j == n // 2 and pools["marca"] and pub_blocks % 2 == 1
            blk.append(("público", take("marca") if ins else take("publico")))
        seq += blk; pub_blocks += 1
    return [x for x in seq if x[1] is not None][:n_shots]

# ---------------------------------------------------------------- calidad de clip y tramo expresivo
class Q:
    def __init__(self, mets):
        allv = lambda k: np.concatenate([np.array(m[k]) for m in mets.values() if m["n"]]) if mets else np.zeros(1)
        self.sh75 = float(np.percentile(allv("sharp"), 75)) or 1
        self.sh25 = float(np.percentile(allv("sharp"), 25))
        self.sb75 = float(np.percentile(allv("subj"), 75)) or 1
        self.fg50 = float(np.percentile(allv("fg"), 50))

    def clip_ok(self, m):
        """Más laxo que antes: el editor usó tomas que el filtro anterior descartaba (blandas o 'confusas')."""
        if not m["n"]:
            return False, "sin cuadros"
        sh, br, fg = np.percentile(m["sharp"], 70), np.median(m["bright"]), np.median(m["fg"])
        if sh < self.sh25 * 0.6: return False, "fuera de foco/blanda"
        if br < 22: return False, "muy oscura"
        if br > 232: return False, "quemada"
        if fg < self.fg50 * 0.35: return False, "confusa (sin figura-fondo)"
        return True, ""

    def window(self, m, i0, i1, e, gem_in, prev_side):
        """Perfil del editor: tramo algo más nítido y con más movimiento del sujeto que el promedio del clip (p~0,6),
        sujeto centrado, zona media del clip (mediana 46 %), sin castigar fuerte el movimiento de cámara y apenas
        atado al In de Gemini (él entra ~2 s después)."""
        sl = slice(i0, i1)
        sharp = min(1.2, float(np.mean(m["sharp"][sl])) / self.sh75)
        xc = float(np.mean(m["xc"][sl]))
        cen = 1 - min(1, abs(xc) * 1.5)
        expr = min(1.0, float(np.mean(m["subj"][sl])) / self.sb75)
        cam = min(1.0, float(np.mean(m["mag"][sl])) / 3)
        br = float(np.mean(m["bright"][sl]))
        mid = 1 - min(1, abs((i0 + i1) / 2 / max(1, m["n"]) - 0.48) * 2.5)
        sc = 1.0 * sharp + 0.6 * cen + 0.8 * expr - 0.3 * cam + 0.35 * mid
        sc -= 0.5 if br < 30 or br > 225 else 0
        sc -= 0.1 * min(1, abs(i0 / TL_FPS - (gem_in + 2.2)) / 5)
        if prev_side is not None and abs(prev_side) > 0.2 and abs(xc) > 0.2 and np.sign(prev_side) != np.sign(xc):
            sc -= 0.5  # salto de eje
        return sc, xc

# ---------------------------------------------------------------- tramos
def choose_ranges(seq, lens_f, mets, q, energies):
    """Barridos como el editor (~46 % de los cortes): la que sale termina con su último cuadro EN el pico del barrido;
    la que entra arranca 1 cuadro después de su pico. La dirección no se empareja (él usa igual u opuesta)."""
    used, out = {}, []
    prev_side, prev_blk, prev_whip, whips_used = None, None, False, 0
    max_whips = int(len(seq) * WHIP_MAX_SHARE)
    so, eo = int(PERFIL["whip_salida_offset_f"]), int(PERFIL["whip_entrada_offset_f"])

    def free(rel, a, b):
        return all(b <= x or a >= y for x, y in used.get(rel, []))

    for i, ((blk, r), nf) in enumerate(zip(seq, lens_f)):
        m, e = mets[r["rel"]], energies[i]
        side = prev_side if blk == prev_blk else None
        n = m["n"]
        normal = None
        for i0 in range(0, max(1, n - nf + 1), 2):
            if free(r["rel"], i0, i0 + nf):
                sc, xc = q.window(m, i0, i0 + nf, e, r["in_s"], side)
                if not normal or sc > normal[0]:
                    normal = (sc, i0, xc, "tramo_expresivo", False)
        best = normal
        if prev_whip:  # entrada: 1 cuadro después del pico de un barrido propio
            for w in m["whips"]:
                i0 = w["f"] + eo; i1 = i0 + nf
                if 0 <= i0 and i1 <= n and w["blur_despues"] <= 4 and free(r["rel"], i0, i1):
                    sc, xc = q.window(m, i0, i1, e, r["in_s"], side)
                    if not best or sc >= best[0] - 0.25:
                        best = (sc, i0, xc, "entra_tras_pico_barrido", False); break
        if whips_used < max_whips and i < len(seq) - 1:  # salida: último cuadro en el pico
            for w in m["whips"]:
                i1 = w["f"] + 1 + so; i0 = i1 - nf
                if i0 < 0 or i1 > n or w["blur_antes"] > WHIP_BLUR_MAX or not free(r["rel"], i0, i1):
                    continue
                sc, xc = q.window(m, i0, i1, e, r["in_s"], side)
                if best and sc >= best[0] - 0.25:
                    kind = "entra_y_sale_en_barrido" if best[3].startswith("entra") and best[1] == i0 else "sale_en_pico_barrido"
                    best = (sc, i0, xc, kind, True)
        if best is None:
            best = (0, 0, 0.0, "tramo_expresivo", False)
        _, i0, xc, kind, wout = best
        used.setdefault(r["rel"], []).append((i0, i0 + nf))
        whips_used += wout
        prev_whip, prev_side, prev_blk = wout, xc, blk
        out.append({"n": i + 1, "bloque": blk, "clip": r["rel"], "path": r["path"], "plano": r["tipo_plano"],
                    "categoria": r["categoria"], "in_s": round(i0 / TL_FPS, 2), "frames": nf, "corte": kind,
                    "energia": round(e, 2), "lado": "izq" if xc < -0.2 else "der" if xc > 0.2 else "centro",
                    "src_fps": r["fps"], "rot": r["rotacion"]})
    # transiciones del editor (la API no las crea → marcadores) y punch-ins estáticos en tramos de público
    rng = np.random.default_rng(16)
    for s in out[1:]:
        if rng.random() < PERFIL["transicion_share"]:
            s["transicion"] = "Brightness Flash" if rng.random() < 0.67 else "Fundido aditivo"
    pub = [s for s in out if s["bloque"] == "público"]
    for s in pub[len(pub) // 2: len(pub) // 2 + max(1, round(len(out) * PERFIL["punch_in_share"]))]:
        s["zoom"] = round(float(rng.uniform(*PERFIL["punch_in_zoom"])), 2)
    return out

# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--timeline", default="Timeline 1")
    ap.add_argument("--min-score", type=float, default=6.0)
    ap.add_argument("--track-name", default="Pre-corte refinado")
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
    onsets, tempo, energy = audio_a1(song, a1[0].GetLeftOffset() / fps, TOTAL / fps, fps)
    TOTAL = TOTAL - int(PERFIL["cola_audio_f"])  # el editor termina V un poco antes que el tema (cola de audio)
    cuts = cut_grid(onsets, TOTAL / fps, energy, fps)
    fr = [round(c * fps) for c in cuts]
    lens_f = [b - a_ for a_, b in zip(fr, fr[1:])]
    mids = [(x + y) / 2 for x, y in zip(cuts, cuts[1:])]
    energies = [energy(t) for t in mids]

    # métricas visuales de todos los candidatos (caché) → filtro de foco/luz/limpieza → re-ranking
    mdir = os.path.join(adir, "motion"); os.makedirs(mdir, exist_ok=True)
    mets = {r["rel"]: metrics(r["path"], os.path.join(mdir, re.sub(r"[^\w.-]", "_", r["rel"]) + "_v2.json")) for r in rows}
    q = Q(mets)
    keep, desc = [], {}
    for r in rows:
        ok, why = q.clip_ok(mets[r["rel"]])
        if not ok:
            desc[why] = desc.get(why, 0) + 1; continue
        m = mets[r["rel"]]
        r = dict(r, score=r["score"] + 1.5 * min(1.2, np.percentile(m["sharp"], 70) / q.sh75) + float(np.median(m["fg"])))
        keep.append(r)
    drop_idx = next((i for i, e in enumerate(energies) if e >= 0.7), len(energies))
    seq = plan_blocks(len(lens_f), keep, drop_idx)
    shots = choose_ranges(seq, lens_f, mets, q, energies)
    assert sum(s["frames"] for s in shots) == TOTAL

    k, base = 1, os.path.join(adir, "montaje_refinado")
    path = base + ".json"
    while os.path.exists(path):
        k += 1; path = f"{base}_v{k}.json"
    secs, last = [], None
    for c, e in zip(cuts, energies):
        sl = (energy(c + 1) - energy(max(0, c - 1))) / 2
        s_ = section(e, sl)
        if s_ != last: secs.append(f"{s_}@{c:.1f}s"); last = s_
    by = lambda key: {v: sum(1 for s in shots if s[key] == v) for v in sorted({s[key] for s in shots})}
    summ = {"frames": TOTAL, "tomas": len(shots), "bpm": round(tempo, 1), "secciones": " ".join(secs),
            "dur_s_por_seccion": {}, "cortes": by("corte"), "lado": by("lado"), "clips_descartados": desc,
            "candidatos": len(keep), "clips_usados": len({s["clip"] for s in shots})}
    for s, c in zip(shots, cuts):
        sec = section(s["energia"], 0)
        summ["dur_s_por_seccion"].setdefault(sec, []).append(s["frames"] / fps)
    summ["dur_s_por_seccion"] = {k_: [round(min(v), 2), round(float(np.mean(v)), 2), round(max(v), 2)] for k_, v in summ["dur_s_por_seccion"].items()}
    blocks = []
    for s in shots:
        if not blocks or blocks[-1][0] != s["bloque"]: blocks.append([s["bloque"], 0])
        blocks[-1][1] += 1
    summ["bloques"] = len(blocks)
    json.dump({"resumen": summ, "tomas": shots}, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    summ["plan"] = path
    if a.dry_run:
        print(json.dumps(summ, ensure_ascii=False)); return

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
    tl.SetTrackName("video", vt, a.track_name)
    infos, rec = [], REC0
    for s in shots:
        it = bypath[os.path.realpath(s["path"])]
        sf = float(it.GetClipProperty("FPS") or s["src_fps"])
        s0 = round(s["in_s"] * sf)
        infos.append({"mediaPoolItem": it, "startFrame": s0, "endFrame": s0 + round(s["frames"] * sf / fps),
                      "trackIndex": vt, "recordFrame": rec, "mediaType": 1})
        rec += s["frames"]
    items = mp.AppendToTimeline(infos) or []
    for it, s in zip(items, shots):  # tomas de costado y punch-ins estáticos (como el editor)
        if s.get("rot") not in (None, "none"):
            it.SetProperty("RotationAngle", PERFIL["rot_costado"]); it.SetProperty("ZoomX", PERFIL["rot_zoom"]); it.SetProperty("ZoomY", PERFIL["rot_zoom"])
        elif s.get("zoom"):
            it.SetProperty("ZoomX", s["zoom"]); it.SetProperty("ZoomY", s["zoom"])
    for s in shots:  # transiciones que la API no puede crear → marcador cian en el corte
        if s.get("transicion"):
            tl.AddMarker(int(sum(x["frames"] for x in shots[:s["n"] - 1])), "Cyan", s["transicion"],
                         "Transición del editor: Brightness Flash 2-6 cuadros / Fundido aditivo 4-6 cuadros", 1)
    v = tl.GetItemListInTrack("video", vt) or []
    summ.update(pista=f"V{vt}", insertados=len(items), inicio=v[0].GetStart() if v else None,
                fin=v[-1].GetEnd() if v else None, fin_A1=REC0 + TOTAL + int(PERFIL["cola_audio_f"]),
                huecos=sum(1 for x, y in zip(v, v[1:]) if y.GetStart() != x.GetEnd()),
                resto_intacto=[x for x in sig() if x[0] != "video" or x[1] != vt] == before,
                transiciones_marcadas=sum(1 for s in shots if s.get("transicion")), punch_ins=sum(1 for s in shots if s.get("zoom")))
    print(json.dumps(summ, ensure_ascii=False))


if __name__ == "__main__":
    main()
