#!/usr/bin/env python3
"""Diseño sonoro para cortes con la MÚSICA EN VARIOS BLOQUES (modo "multibloque", NO FIESTA 2026-12-26).

Misma mecánica y niveles que sfx_bloques.py (UOPA DIC), más:
  - La música se lee de A1 y A2 (todos los ítems con media que empiezan antes del fin de V1), en bloques sucesivos;
    los onsets y los LUFS se miden por bloque y cada SFX se nivela contra el bloque donde cae su pico.
  - Riser AL INICIO: arranca en el cuadro 0 y aterriza en el corte más cercano al primer marcador (≥1 s), con un hit.
  - Cada cambio de bloque musical: riser que carga + whoosh + sub-drop/golpe en el corte (sin doble whoosh).
  - Remate final riser + hit + cola en el último corte; todo (SFX y ambiente) se corta en el último cuadro de V1 con
    fade-out horneado ≥12 cuadros: nada suena sobre negro.
  - Ambiente de público (Cheering Crowd) en pista propia, en loop hasta el final de V1.
Nunca toca V1, A1, A2 ni pistas con contenido; pistas nuevas "SFX n" + "Ambiente público"; copias en 02_SFX_MEZCLA y bin
nuevo "SFX mezcla (auto)".

  python3 sfx_multibloque.py --dir "<carpeta de clips>" [--timeline "Timeline 1"] --sfx-bin "SONIDOS ORGANIZADOS" [--dry-run]
"""
import argparse, collections as C, json, math, os, re, subprocess, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.append("/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting/Modules")
import precorte_bloques as pb  # métricas de movimiento, transientes, perfil

TLF = 25.0
CLASS = [("riser", r"riser|raiser|uplift|rise\b|build ?up|swell"), ("subdrop", r"sub ?drop|bass ?drop|downlift"),
         ("ambiente", r"crowd|cheer|applau|aplaus|audience|p[uú]blico|room ?tone|party|fiesta"),
         ("whoosh_hit", r"whoosh.{0,6}hit"), ("whoosh", r"whoosh|woosh|swoosh|swish|swipe"),
         ("tonal", r"tonal|accent|chord|acorde|stinger|shimmer|bell"), ("hit", r"hit|impact|thud|boom|punch|slam")]
EXCL = r"flame|fire|gun|disparo|beat|theme|song|lucki|bossa|projector|burn sound|noise"
# Estándar del editor (aprendido de su ajuste a mano en UOPA DIC, 2026-12-16). Niveles = nivel momentáneo máx (400 ms)
# de cada SFX menos los LUFS integrados de A1. estilo.md › sfx.niveles_rel_A1 / fades_f / evitar los pisa.
NIVELES = {"whoosh": -9.0, "whoosh_secundario": -17.0, "whoosh_hit": -9.0, "hit": -14.0, "subdrop": -7.0, "tonal": -14.0,
           "riser_intro": -21.0, "remate_riser": -9.0, "remate_hit": -11.5, "remate_cola": -9.0, "ambiente": -23.5}
FADES_F = {"whoosh": (6, 10), "whoosh_hit": (8, 14), "hit": (2, 8), "subdrop": (4, 8), "tonal": (2, 8), "riser": (7, 4),
           "ambiente": (9, 18)}  # (fade-in, fade-out) en cuadros, horneados en la copia
EVITAR = ["Paper Whoosh", "FM BELL"]
MAXDUR = {"riser": 12, "subdrop": 8, "whoosh_hit": 5, "whoosh": 3, "tonal": 8, "hit": 7, "ambiente": 999}


def estilo_prefs():
    try:
        s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "estilo.md"), encoding="utf-8").read()
        j = json.loads(re.search(r"```json\n(.*?)\n```", s, re.S).group(1))
        return j.get("preferred_resources", {}), j.get("sfx", {})
    except Exception:
        return {}, {}


def tc_secs(tc):
    p = [int(x) for x in re.split(r"[:;]", tc or "0:0:0:0")]
    return p[0] * 3600 + p[1] * 60 + p[2] + p[3] / TLF


def analyze_sfx(path, cache):
    """Pico (s) de la envolvente RMS 5 ms, nivel momentáneo máx (dBFS, ventana 400 ms) y duración."""
    if path in cache:
        return cache[path]
    import librosa
    y, sr = librosa.load(path, sr=22050, mono=True)
    hop = int(sr * 0.005)
    rms = librosa.feature.rms(y=y, frame_length=hop * 2, hop_length=hop)[0]
    w = max(1, int(0.4 / 0.005))
    mm = np.sqrt(np.convolve(rms ** 2, np.ones(w) / w, mode="same"))
    r = {"peak_s": round(float(np.argmax(rms)) * 0.005, 3), "dur_s": round(len(y) / sr, 3),
         "mmax_db": round(float(20 * np.log10(mm.max() + 1e-9)), 2)}
    cache[path] = r
    return r


def a1_loudness(path, start, dur):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", path, "-af",
                        "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    I = re.findall(r"I:\s+(-?[\d.]+) LUFS", p); LRA = re.findall(r"LRA:\s+([\d.]+) LU", p); TP = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", p)
    return float(I[-1]), float(LRA[-1]) if LRA else None, float(TP[-1]) if TP else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--timeline", default="Timeline 1")
    ap.add_argument("--sfx-bin", default="SFX")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    prefs, sfxp = estilo_prefs()
    adir = os.path.join(a.dir, "00_ANALISIS_GEMINI")

    import DaVinciResolveScript as dvr
    p = dvr.scriptapp("Resolve").GetProjectManager().GetCurrentProject(); mp = p.GetMediaPool()
    tl = next(t for t in (p.GetTimelineByIndex(i) for i in range(1, p.GetTimelineCount() + 1)) if t.GetName() == a.timeline)
    fps = float(tl.GetSetting("timelineFrameRate"))
    v1all = tl.GetItemListInTrack("video", 1)
    VE = max(x.GetEnd() for x in v1all)
    mus = sorted([x for i in (1, 2) for x in (tl.GetItemListInTrack("audio", i) or []) if x.GetMediaPoolItem() and x.GetStart() < VE],
                 key=lambda x: x.GetStart())
    REC0, A1END = mus[0].GetStart(), min(max(x.GetEnd() for x in mus), VE)
    segs = []  # (rec0, rec1, path, offset_s): cada bloque de música hasta el inicio del siguiente
    for j, x in enumerate(mus):
        r1 = mus[j + 1].GetStart() if j + 1 < len(mus) else A1END
        segs.append((x.GetStart(), r1, x.GetMediaPoolItem().GetClipProperty("File Path"), x.GetLeftOffset() / fps))
    v1 = [x for x in v1all if x.GetStart() < A1END]
    shots = [x for x in v1 if x.GetMediaPoolItem()]
    trans = [x for x in v1 if not x.GetMediaPoolItem()]
    VEND = max(x.GetEnd() for x in shots)

    # ---------------- eventos
    ev = []  # (frame, tipo, detalle)
    for t in trans:
        n = t.GetName().lower(); c = (t.GetStart() + t.GetEnd()) // 2
        if "flash" in n: ev.append((c, "flash", t.GetName()))
        elif "zoom" in n: ev.append((c, "zoom", t.GetName()))
    mdir = os.path.join(adir, "motion")
    mets = {}
    def met(it):
        path = it.GetMediaPoolItem().GetClipProperty("File Path")
        if path not in mets:
            rel = os.path.relpath(path, a.dir)
            mets[path] = pb.metrics(path, os.path.join(mdir, re.sub(r"[^\w.-]", "_", rel) + "_v2.json"))
        return mets[path]
    prev_zoom = None
    for x, y in zip(shots, shots[1:]):
        mx, my = met(x), met(y)
        out_f = int(round(x.GetSourceStartFrame())) + x.GetDuration() - 1
        in_f = int(round(y.GetSourceStartFrame()))
        if any(abs(w["f"] - out_f) <= 4 for w in mx["whips"]) or any(abs(w["f"] - in_f) <= 4 for w in my["whips"]):
            ev.append((y.GetStart(), "barrido", ""))
    for x in shots:
        z = x.GetProperty("ZoomX"); r = x.GetProperty("RotationAngle") or 0
        if z and abs(r) < 1 and prev_zoom is not None and abs(z - prev_zoom) > 0.1 and z > 1.05:
            ev.append((x.GetStart(), "zoom", f"zoom {z:.2f}"))
        prev_zoom = z if abs(r) < 1 else prev_zoom
    onsets = []
    for r0, r1, pth, o in segs:
        on, _, _ = pb.audio_a1(pth, o, (r1 - r0) / fps, fps)
        onsets += [((r0 - REC0) / fps + t, v) for t, v in on if 3 <= t * fps <= (r1 - r0) - 3]
    for r0, _, _, _ in segs[1:]:  # cambio de bloque musical: riser que carga + golpe en el corte
        ev.append((r0, "bloque", ""))
    cut_f = [x.GetStart() for x in shots[1:]]
    strong = sorted(onsets, key=lambda o: -o[1])
    impacts = []
    for o, s in strong:
        f = REC0 + round(o * fps)
        c = min(cut_f, key=lambda k: abs(k - f))
        if abs(c - f) <= 2 and all(abs(c - k) > 25 for k in impacts) and all(abs(c - e[0]) > 12 for e in ev if e[1] in ("flash", "bloque")):
            impacts.append(c)
        if len(impacts) >= int(sfxp.get("impactos_clave", 3)): break
    ev += [(f, "impacto", "") for f in impacts]
    # funde barrido+flash en el mismo corte → whoosh_hit
    flashes = [e for e in ev if e[1] == "flash"]
    merged = []
    for e in ev:
        if e[1] == "barrido" and any(abs(e[0] - f[0]) <= 3 for f in flashes):
            continue
        if e[1] == "flash" and any(abs(e[0] - b[0]) <= 3 for b in ev if b[1] == "barrido"):
            e = (e[0], "flash_barrido", e[2])
        merged.append(e)
    ev = sorted(set(merged))
    hits = sorted([e[0] for e in ev if e[1] in ("flash", "flash_barrido", "impacto")])
    # riser AL INICIO (pedido del editor, NO FIESTA 2026-12-26): arranca en el cuadro 0 y aterriza en el corte de entrada al B1 (primer marcador),
    # con un golpe en el aterrizaje
    mk = sorted(k for k in (tl.GetMarkers() or {}) if k >= 25)  # primer marcador de bloque (≥1 s) o, si no hay, 2 s
    land = REC0 + (mk[0] if mk else 50)
    first_hit = min(cut_f, key=lambda c: abs(c - land))
    ev = [e for e in ev if not (e[1] == "impacto" and abs(e[0] - first_hit) <= 12)] + [(first_hit, "impacto_intro", "")]
    # nada de doble whoosh en los cambios de bloque
    bl = [e[0] for e in ev if e[1] == "bloque"]
    ev = [e for e in ev if not (e[1] == "barrido" and any(abs(e[0] - b) <= 3 for b in bl))]
    last_cut = max([c for c in cut_f if VEND - c >= fps * 0.4] or [cut_f[-1]])
    ev += [(first_hit, "riser_intro", ""), (last_cut, "remate", "")]

    # ---------------- biblioteca
    def walk(f):
        for c in f.GetClipList() or []: yield c
        for s in f.GetSubFolderList() or []: yield from walk(s)
    sbin = next(f for f in mp.GetRootFolder().GetSubFolderList() if f.GetName().lower() == a.sfx_bin.lower())
    lib = C.defaultdict(list)
    for c in walk(sbin):
        n = c.GetName(); nl = n.lower(); d = tc_secs(c.GetClipProperty("Duration"))
        if re.search(EXCL, nl): continue
        k = next((k for k, rx in CLASS if re.search(rx, nl)), None)
        if k and d <= MAXDUR[k] and d > 0.2:
            lib[k].append((n, c))
    pref = lambda k, names: sorted(lib[k], key=lambda t: (not any(t[0].startswith(p_.split(" (")[0]) for p_ in names), t[0]))
    lib["whoosh"] = pref("whoosh", prefs.get("whoosh", []))
    lib["hit"] = pref("hit", prefs.get("impact", ["Trailer Thud Hit"]))
    lib["riser"] = pref("riser", prefs.get("riser", []))
    lib["ambiente"] = pref("ambiente", prefs.get("ambience", ["Cheering Crowd"]))
    niv = dict(NIVELES, **sfxp.get("niveles_rel_A1", {}))
    fades = dict(FADES_F, **{k: tuple(v) for k, v in sfxp.get("fades_f", {}).items()})
    evitar = [e.lower() for e in sfxp.get("evitar", EVITAR)]
    for k in lib:
        ok = [t for t in lib[k] if not any(e in t[0].lower() for e in evitar)]
        lib[k] = ok or lib[k]
    rot = C.Counter()
    def pick(k, alt=()):
        for kk in (k,) + tuple(alt):
            if lib[kk]:
                n, c = lib[kk][rot[kk] % min(len(lib[kk]), 8)]; rot[kk] += 1
                return kk, n, c
        return None

    plan = []  # (peak_frame, clase, evento)
    flash_cycle = sfxp.get("ciclo_flash", ["hit", "hit", "subdrop"])  # el editor sacó el acento tonal (campana)
    nf = 0
    wh = []  # picos de whoosh ya puestos
    for f, t, d in sorted(ev):
        if t in ("barrido", "zoom"):
            if sum(abs(f - w) <= 5 for w in wh) >= 2: continue  # nunca 3 whooshes en ±5 cuadros
            plan.append((f, pick("whoosh"), t)); wh.append(f)
        elif t == "flash_barrido": plan.append((f, pick("whoosh_hit", ("hit",)), t)); wh.append(f)
        elif t == "flash": plan.append((f, pick(flash_cycle[nf % len(flash_cycle)], ("hit",)), t)); nf += 1
        elif t == "impacto": plan.append((f, pick("subdrop", ("hit",)) if not impacts.index(f) else pick("hit"), t))
        elif t == "riser_intro": plan.append((f, pick("riser"), t))
        elif t == "impacto_intro": plan.append((f, pick("hit"), "impacto"))
        elif t == "bloque":
            plan += [(f, pick("riser"), "bloque riser"), (f, pick("whoosh"), "bloque whoosh"), (f, pick("subdrop", ("hit",)), "bloque golpe")]
            wh.append(f)
        elif t == "remate":
            plan += [(f, pick("riser"), "remate riser"), (f, pick("hit"), "remate hit"), (f, pick("subdrop", ("tonal",)), "remate cola")]
    plan = [x for x in plan if x[1]]

    # ---------------- picos, nivel, colocación
    cpath = os.path.join(adir, "sfx_picos.json")
    cache = json.load(open(cpath)) if os.path.exists(cpath) else {}
    LU = [a1_loudness(pth, o, (r1 - r0) / fps) for r0, r1, pth, o in segs]
    I, LRA, TP = LU[0]
    def Iat(f):
        return next((LU[j][0] for j in range(len(segs) - 1, -1, -1) if f >= segs[j][0]), LU[0][0])
    off = niv["whoosh"]; target = I + off
    place = []; wpk = []
    def rol(k, why, f):
        if why == "riser_intro": return "riser_intro"
        if why.startswith("remate"): return "remate_" + why.split()[1]
        if why == "bloque riser": return "remate_riser"
        if why == "bloque whoosh": return "whoosh"
        if why == "bloque golpe": return "subdrop" if k == "subdrop" else "hit"
        if k == "whoosh":  # capa coincidente (≤3 cuadros de otro whoosh): la segunda va ~8 dB abajo
            r = "whoosh_secundario" if any(abs(f - w) <= 3 for w in wpk) else "whoosh"; wpk.append(f); return r
        return k
    for f, (k, n, c), why in plan:
        an = analyze_sfx(c.GetClipProperty("File Path"), cache)
        pk = int(an["peak_s"] * fps); trim = an["peak_s"] - pk / fps  # recorte sub-cuadro: pico justo en un cuadro
        rec = f - pk
        if rec < REC0: trim += (REC0 - rec) / fps; rec = REC0  # el riser no puede empezar antes del timeline
        L = math.ceil((an["dur_s"] - trim) * fps)
        place.append({"rec": rec, "end": rec + L, "s0": 0, "s1": L, "trim_s": round(trim, 4), "clase": k, "archivo": n,
                      "evento": why, "pico_en": f, "rol": (r_ := rol(k, why, f)), "nivel_rel_A1": niv.get(r_, off),
                      "gain_db": round(float(np.clip(Iat(f) + niv.get(r_, off) - an["mmax_db"], -40, 6)), 1), "I_bloque": Iat(f),
                      "fade_f": list(fades.get(k, (0, 0))), "pk_f": f - rec,
                      "src": c.GetClipProperty("File Path")})
    amb = pick("ambiente")
    if amb:
        an = analyze_sfx(amb[2].GetClipProperty("File Path"), cache)
        L = int(an["dur_s"] * fps); g = round(float(np.clip(I + niv["ambiente"] - an["mmax_db"], -50, 0)), 1)
        asrc = amb[2].GetClipProperty("File Path")
        t = REC0; seg = []
        while t < VE:
            n_ = min(L, VE - t)
            seg.append({"rec": t, "end": t + n_, "s0": 0, "s1": n_, "clase": "ambiente", "archivo": amb[1], "evento": "ambiente",
                        "pico_en": None, "gain_db": g, "trim_s": 0.0, "src": asrc, "fade_f": [0, 0], "pk_f": 0})
            t += n_
        seg[0]["fade_f"][0] = fades["ambiente"][0]; seg[-1]["fade_f"][1] = fades["ambiente"][1]
    for x in place + (seg if amb else []):
        if x["end"] > VE:
            cut = x["end"] - VE; x["s1"] -= cut; x["end"] = VE
            x["fade_f"] = [x["fade_f"][0], max(x["fade_f"][1], 12)]; x["cortado_al_final_f"] = cut
    if amb:
        seg = [x for x in seg if x["s1"] > x["s0"]]
    json.dump(cache, open(cpath, "w"))
    lanes = []  # cascada
    for x in sorted(place, key=lambda x: x["rec"]):
        for i, end in enumerate(lanes):
            if end < x["rec"]: x["lane"] = i; lanes[i] = x["end"]; break  # 1 cuadro de margen
        else:
            x["lane"] = len(lanes); lanes.append(x["end"])
    summ = {"bloques_LUFS": [[r0 - REC0, r1 - REC0, round(l[0], 1)] for (r0, r1, _, _), l in zip(segs, LU)], "A1_LUFS": I, "A1_LRA": LRA, "A1_peak_dBFS": TP, "niveles_rel_A1": niv, "objetivo_whoosh_dB": round(target, 1),
            "eventos": dict(C.Counter(e[1] for e in ev)), "sfx": len(place), "pistas_sfx": len(lanes),
            "por_clase": dict(C.Counter(x["clase"] for x in place)), "ambiente": amb[1] if amb else None,
            "ambiente_gain_db": seg[0]["gain_db"] if amb else None,
            "pendiente_a_mano": f"fade-out de {int(sfxp.get('a1_fade_out_f', 21))} cuadros en A1 (estándar del editor)"}
    k, base = 1, os.path.join(adir, "sfx_plan")
    path = base + ".json"
    while os.path.exists(path): k += 1; path = f"{base}_v{k}.json"
    json.dump({"resumen": summ, "sfx": place + (seg if amb else [])},
              open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    summ["plan"] = path
    if a.dry_run:
        print(json.dumps(summ, ensure_ascii=False)); return

    # ---------------- Resolve: pistas vacías existentes (A2…) y nuevas; nada con contenido se toca
    sig = lambda: [(t, i, x.GetStart(), x.GetEnd(), x.GetLeftOffset()) for t in ("video", "audio")
                   for i in range(1, tl.GetTrackCount(t) + 1) for x in (tl.GetItemListInTrack(t, i) or [])]
    before = sig()
    empty = [i for i in range(2, tl.GetTrackCount("audio") + 1) if not tl.GetItemListInTrack("audio", i)]
    need = len(lanes) + (1 if amb else 0)
    while len(empty) < need:
        tl.AddTrack("audio", "stereo"); empty.append(tl.GetTrackCount("audio"))
    tracks = empty[:need]
    for i, t in enumerate(tracks[:len(lanes)]): tl.SetTrackName("audio", t, f"SFX {i + 1}")
    if amb: tl.SetTrackName("audio", tracks[-1], "Ambiente público")
    # ganancia y recorte de cabeza horneados en copias (la API no deja poner volumen)
    odir = os.path.join(a.dir, "02_SFX_MEZCLA"); os.makedirs(odir, exist_ok=True)
    allx = [(x, tracks[x["lane"]]) for x in place] + ([(x, tracks[-1]) for x in seg] if amb else [])
    for x, _ in allx:
        stem = re.sub(r"[^\w.-]+", "_", os.path.splitext(x["archivo"])[0])[:50]
        L_ = x["s1"] - x["s0"]
        fi = min(x["fade_f"][0], max(x["pk_f"] - 2, 0), L_ // 2)  # el fade-in nunca alcanza el pico
        fo = min(x["fade_f"][1], max(L_ - x["pk_f"] - 2, 0), L_ // 2)
        x["baked"] = os.path.join(odir, f"{stem}_t{int(x['trim_s'] * 1e4)}_g{x['gain_db']:+.1f}dB_f{fi}-{fo}_L{L_}.wav")
        af = f"volume={x['gain_db']}dB"
        if fi: af += f",afade=t=in:st=0:d={fi / fps:.3f}"
        if fo: af += f",afade=t=out:st={(L_ - fo) / fps:.3f}:d={fo / fps:.3f}"
        if not os.path.exists(x["baked"]):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", x["src"], "-ss", f"{x['trim_s']:.4f}", "-t", f"{L_ / fps:.3f}",
                            "-af", af, "-ar", "48000", "-c:a", "pcm_s24le", x["baked"]], check=True)
    root = mp.GetRootFolder(); names = {f.GetName() for f in root.GetSubFolderList()}
    bname = next(x for x in ["SFX mezcla (auto)"] + [f"SFX mezcla (auto) v{i}" for i in range(2, 50)] if x not in names)
    prevf = mp.GetCurrentFolder(); mp.SetCurrentFolder(mp.AddSubFolder(root, bname))
    imp = {os.path.realpath(c.GetClipProperty("File Path")): c for c in mp.ImportMedia(sorted({x["baked"] for x, _ in allx})) or []}
    mp.SetCurrentFolder(prevf)
    p.SetCurrentTimeline(tl)
    infos = [{"mediaPoolItem": imp[os.path.realpath(x["baked"])], "startFrame": x["s0"], "endFrame": x["s1"], "trackIndex": t,
              "recordFrame": x["rec"], "mediaType": 2} for x, t in allx]
    items = mp.AppendToTimeline(infos) or []
    off_sync = [abs(it.GetStart() - x["rec"]) for it, (x, _) in zip(items, allx)]
    summ.update(insertados=len(items), de=len(allx), pistas=[f"A{t}" for t in tracks], bin_nuevo=bname, ganancia="horneada en copias WAV",
                desfase_max_f=max(off_sync) if off_sync else None,
                v_a1_a2_intactos=[s for s in sig() if s[0] == "video" or s[1] not in tracks] == [s for s in before if s[0] == "video" or s[1] not in tracks])
    print(json.dumps(summ, ensure_ascii=False))


if __name__ == "__main__":
    main()
