#!/usr/bin/env python3
import argparse, fcntl, hashlib, importlib.util, json, math, os, re, shutil, struct, subprocess, sys, tempfile, threading
from datetime import datetime, timezone
from pathlib import Path

HOME = Path.home()
ROOT = Path("/storage/emulated/0/MFTH")
SYSTEM = HOME / "MFTH_SYSTEM"
KEY = SYSTEM / "MFTH_SECRET.key"
COUNTER = SYSTEM / "LAST_ID"
REGISTRY = SYSTEM / "REGISTRY.tsv"
FAILED_REGISTRY = SYSTEM / "FAILED_REGISTRY.tsv"
LOCK = SYSTEM / ".MFTH_V7_LOCK"
ID_LOCK = SYSTEM / ".MFTH_ID_LOCK"
INBOX_SINGLE = ROOT / "V3/INBOX/SINGLES"
INBOX_ALBUM = ROOT / "V3/INBOX/ALBUMS"
COVERS = ROOT / "COVERS"
OUT = ROOT / "V7"
MASTER, STREAM, MP3, REPORTS, FINGERPRINTS, TEMP = [OUT / x for x in ("MASTER_FINAL", "STREAMING", "MP3_320", "REPORTS", "ACOUSTID_OUTBOX", "TEMP")]
ARTIST, ALBUM_ARTIST, PUBLISHER, COPYRIGHT_TEXT = "Mahmoud Zuine", "MFTH Studio", "MFTH", "MFTH Studio"
SIGNATURE = "MUSIC FROM THE HEART | Made in Morocco"
AUDIO_EXTS = (".wav", ".flac", ".mp3", ".aiff", ".aif", ".m4a", ".ogg")
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp")
MASTER_TARGET_LUFS, STREAM_TARGET_LUFS, LUFS_TOLERANCE_LU, TRUE_PEAK_DBTP, TARGET_LRA, MAX_CORRECTION_PASSES = -13.0, -14.0, 0.3, -1.0, 11.0, 4
SPOTIFY_REF_LUFS, SPOTIFY_MAX_TP_DBTP, SPOTIFY_LOUD_MASTER_MAX_TP_DBTP, ALBUM_LUFS_SPREAD_WARN_LU = -14.0, -1.0, -2.0, 2.5
_AUDIOWMARK_JSON_SUPPORTED = None

def ensure_dirs():
    for d in (SYSTEM, MASTER, STREAM, MP3, REPORTS, FINGERPRINTS, TEMP): d.mkdir(parents=True, exist_ok=True)

def run_cmd(cmd, capture=False, check=True):
    p = subprocess.run([str(x) for x in cmd], stdout=subprocess.PIPE if capture else subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if check and p.returncode != 0:
        raise RuntimeError("Commande échouée:\n" + " ".join(str(x) for x in cmd) + "\n" + (p.stderr[-2500:] if p.stderr else ""))
    return p

def available(name): return shutil.which(name) is not None
def _mod(name):
    try: return importlib.util.find_spec(name) is not None
    except Exception: return False

def detect_optional_tools():
    return {k: {"available": _mod(m), "default_enabled": d} for k, m, d in [
        ("essentia", "essentia.standard", True), ("pedalboard", "pedalboard", False),
        ("matchering", "matchering", False), ("musicbrainzngs", "musicbrainzngs", False), ("pyacoustid", "acoustid", False)
    ]}

def check_dependencies():
    missing = [x for x in ("ffmpeg", "ffprobe", "fpcalc", "audiowmark") if not available(x)]
    if missing: raise RuntimeError("Outils manquants: " + ", ".join(missing))
    try: import mutagen  # noqa: F401
    except ImportError as exc: raise RuntimeError("Module mutagen absent.") from exc

def audiowmark_supports_json():
    global _AUDIOWMARK_JSON_SUPPORTED
    if _AUDIOWMARK_JSON_SUPPORTED is not None: return _AUDIOWMARK_JSON_SUPPORTED
    h = run_cmd(["audiowmark", "--help"], capture=True, check=False)
    if "--json" not in ((h.stdout or "") + (h.stderr or "")).lower():
        _AUDIOWMARK_JSON_SUPPORTED = False; return False
    pr = run_cmd(["audiowmark", "get", "--json"], capture=True, check=False)
    txt = ((pr.stdout or "") + (pr.stderr or "")).lower()
    _AUDIOWMARK_JSON_SUPPORTED = not any(t in txt for t in ("unknown option", "unrecognized option", "invalid option"))
    return _AUDIOWMARK_JSON_SUPPORTED

def verify_key_non_destructive():
    if not KEY.exists() or not KEY.is_file() or not os.access(KEY, os.R_OK) or KEY.stat().st_size == 0:
        raise RuntimeError(f"Clé {KEY} absente, illisible ou vide (aucune régénération).")

def atomic_write_bytes(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tmp_", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as f: f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, path)
    except Exception: Path(tmp).unlink(missing_ok=True); raise

def atomic_write_text(path, text): atomic_write_bytes(path, text.encode("utf-8"))
def atomic_copy_file(src, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tmp_", dir=str(dest.parent))
    try:
        with src.open("rb") as fs, os.fdopen(fd, "wb") as fd_out:
            while b := fs.read(1048576): fd_out.write(b)
            fd_out.flush(); os.fsync(fd_out.fileno())
        os.replace(tmp, dest)
    except Exception: Path(tmp).unlink(missing_ok=True); raise

def natural_key(p):
    name = p.name if isinstance(p, Path) else str(p)
    return tuple((0, int(t)) if t.isdigit() else (1, t.lower()) for t in re.split(r"(\d+)", name) if t)

def safe_name(s): return re.sub(r'[\\/:*?"<>|]+', "_", s).strip() or "MFTH_TRACK"
def sanitize_tsv(v): return re.sub(r"[\t\r\n]+", " ", str(v or "")).strip()

def append_registry_row(path, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with ID_LOCK.open("a+") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        try:
            with path.open("a", encoding="utf-8") as f: f.write("\t".join(sanitize_tsv(x) for x in fields) + "\n"); f.flush(); os.fsync(f.fileno())
        finally: fcntl.flock(lf, fcntl.LOCK_UN)

def allocate_next_id():
    ID_LOCK.parent.mkdir(parents=True, exist_ok=True)
    with ID_LOCK.open("a+") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        try:
            old = int(COUNTER.read_text().strip()) if COUNTER.exists() and COUNTER.read_text().strip().isdigit() else 0
            for rf in (REGISTRY, FAILED_REGISTRY):
                if rf.exists():
                    for m in re.finditer(r"MFTH(\d+)", rf.read_text(errors="ignore")): old = max(old, int(m.group(1)))
            atomic_write_text(COUNTER, str(old + 1))
            return f"MFTH{old + 1:06d}"
        finally: fcntl.flock(lf, fcntl.LOCK_UN)

def probe_audio(path):
    p = run_cmd(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=codec_name,sample_fmt,sample_rate,channels,bits_per_sample,bits_per_raw_sample,bit_rate", "-show_entries", "format=duration,bit_rate", "-of", "json", path], capture=True)
    d = json.loads(p.stdout); s = (d.get("streams") or [None])[0]
    if not s: raise RuntimeError(f"Aucun flux audio dans {path}")
    fmt = d.get("format") or {}
    bits = next((int(x) for x in (s.get("bits_per_raw_sample"), s.get("bits_per_sample")) if x and str(x).isdigit() and int(x) > 0), None)
    br = s.get("bit_rate") or fmt.get("bit_rate")
    return {"codec": s.get("codec_name"), "sample_rate": int(s.get("sample_rate") or 0), "channels": int(s.get("channels") or 0), "bits": bits, "bitrate_kbps": round(int(br)/1000, 2) if br and str(br).isdigit() else None, "duration_sec": round(float(fmt.get("duration") or 0), 3)}

def verify_flac_24bit(info, label):
    if info.get("codec") != "flac" or info.get("sample_rate") != 48000 or info.get("bits") != 24:
        raise RuntimeError(f"{label}: FLAC invalide {info}")

def verify_mp3_320(info):
    br = info.get("bitrate_kbps")
    if info.get("codec") != "mp3" or info.get("sample_rate") != 48000 or info.get("channels") != 2 or br is None or not (310 <= br <= 330):
        raise RuntimeError(f"MP3_320 invalide {info}")

def verify_decode_integrity(path):
    p = run_cmd(["ffmpeg", "-v", "error", "-i", path, "-f", "null", "-"], capture=True, check=False)
    return p.returncode == 0 and not (p.stderr or "").strip()

def measure_loudness(path, target_i=STREAM_TARGET_LUFS, target_tp=TRUE_PEAK_DBTP, target_lra=TARGET_LRA):
    p = run_cmd(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}:print_format=json", "-f", "null", "-"], capture=True, check=False)
    ms = re.findall(r"\{\s*\"input_i\".*?\}", p.stderr or "", re.S)
    if not ms: return {"error": "loudnorm indisponible"}
    raw = json.loads(ms[-1])
    f = lambda k: float(raw[k]) if raw.get(k) not in (None, "") and math.isfinite(float(raw[k])) else None
    return {"integrated_lufs": f("input_i"), "true_peak_dbtp": f("input_tp"), "lra": f("input_lra"), "raw": raw}

def evaluate_spotify_profile(m_l, s_l, p_l):
    m_i, m_tp, p_tp, s_tp = m_l.get("integrated_lufs"), m_l.get("true_peak_dbtp"), p_l.get("true_peak_dbtp"), s_l.get("true_peak_dbtp")
    loud = m_i is not None and m_i > SPOTIFY_REF_LUFS
    req_tp = SPOTIFY_LOUD_MASTER_MAX_TP_DBTP if loud else SPOTIFY_MAX_TP_DBTP
    clip_risk = any(x is not None and x > lim for x, lim in ((m_tp, -0.5), (s_tp, -0.5), (p_tp, -0.1)))
    notes = []
    if loud: notes.append(f"Master ({m_i} LUFS) > -14 LUFS ; TP recommandé <= {req_tp} dBTP.")
    if p_tp is not None and p_tp > SPOTIFY_MAX_TP_DBTP: notes.append(f"MP3 TP {p_tp} dBTP > -1 dBTP.")
    if clip_risk: notes.append("Risque clipping inter-échantillons.")
    return {"reference_playback_lufs": SPOTIFY_REF_LUFS, "is_louder_than_ref": loud, "recommended_max_tp_dbtp": req_tp, "compliant_streaming_flac": (s_tp is not None and s_tp <= SPOTIFY_MAX_TP_DBTP and not clip_risk), "compliant_master_guideline": (m_tp is not None and m_tp <= req_tp and not clip_risk), "notes": notes}

def analyze_with_essentia(audio_path):
    if not _mod("essentia.standard"): return {"available": False, "reason": "Essentia absent/incompatible Termux"}
    try:
        import essentia.standard as es
        y = es.MonoLoader(filename=str(audio_path), sampleRate=44100)()
        bpm, ticks, conf, _, _ = es.RhythmExtractor2013(method="multifeature")(y)
        key, scale, k_str = es.KeyExtractor()(y)
        return {"available": True, "bpm": round(float(bpm), 2), "bpm_confidence": round(float(conf), 3), "beats": len(ticks), "key": key, "scale": scale, "key_strength": round(float(k_str), 3)}
    except Exception as exc:
        return {"available": False, "reason": f"Repli FFmpeg: {exc}"}

def apply_optional_pedalboard(src, dst, enabled):
    if not enabled: return {"enabled": False, "applied": False}
    if not _mod("pedalboard"): return {"enabled": True, "applied": False, "reason": "pedalboard absent"}
    try:
        from pedalboard import HighpassFilter, Pedalboard
        from pedalboard.io import AudioFile
        with AudioFile(str(src)) as f: audio, sr = f.read(f.frames), f.samplerate
        out = Pedalboard([HighpassFilter(cutoff_frequency_hz=20.0)])(audio, sr)
        with AudioFile(str(dst), "w", sr, out.shape[0]) as f: f.write(out)
        return {"enabled": True, "applied": True}
    except Exception as exc:
        return {"enabled": True, "applied": False, "reason": str(exc)}

def compare_with_reference_matchering(target_wav, ref_path):
    if not ref_path or not ref_path.exists(): return {"requested": False, "performed": False}
    rl = measure_loudness(ref_path); tl = measure_loudness(target_wav)
    delta = round(tl["integrated_lufs"] - rl["integrated_lufs"], 2) if rl.get("integrated_lufs") is not None and tl.get("integrated_lufs") is not None else None
    return {"requested": True, "performed": True, "matchering_lib_available": _mod("matchering"), "reference_lufs": rl.get("integrated_lufs"), "target_lufs": tl.get("integrated_lufs"), "lufs_delta_vs_ref": delta, "indicative_only": True}

def detect_image_mime(path):
    if not path or not path.is_file(): return None
    h = path.read_bytes()[:16]
    if h.startswith(b"\x89PNG\r\n\x1a\n"): return "image/png"
    if h.startswith(b"\xff\xd8\xff"): return "image/jpeg"
    if len(h) >= 12 and h[:4] == b"RIFF" and h[8:12] == b"WEBP": return "image/webp"
    return {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}.get(path.suffix.lower())

def select_cover(title, album):
    if COVERS.is_dir():
        files = [p for p in sorted(COVERS.iterdir(), key=natural_key) if p.is_file() and p.suffix.lower() in IMAGE_EXTS and detect_image_mime(p)]
        for target in (album, title):
            nt = re.sub(r"[^a-z0-9]+", " ", (target or "").lower()).strip()
            hits = [p for p in files if re.sub(r"[^a-z0-9]+", " ", p.stem.lower()).strip() == nt]
            if len(hits) == 1: return hits[0]
        if files: return files[0]
    return None

def write_and_verify_metadata(path, title, album, track_num, mfth_id, cover_path):
    from mutagen.flac import FLAC, Picture
    from mutagen.id3 import APIC, COMM, TALB, TCON, TIT2, TPE1, TPE2, TPUB, TRCK, TXXX
    from mutagen.mp3 import MP3
    mime = detect_image_mime(cover_path) if cover_path else None
    cov = cover_path.read_bytes() if (cover_path and mime) else None
    if path.suffix.lower() == ".flac":
        a = FLAC(path)
        for k, v in [("TITLE", title), ("ARTIST", ARTIST), ("ALBUMARTIST", ALBUM_ARTIST), ("ALBUM", album), ("PUBLISHER", PUBLISHER), ("GENRE", "Electronic"), ("TRACKNUMBER", str(track_num)), ("COPYRIGHT", COPYRIGHT_TEXT), ("COMMENT", SIGNATURE), ("MFTH_ID", mfth_id)]: a[k] = v
        a.clear_pictures()
        if cov:
            pic = Picture(); pic.type, pic.mime, pic.desc, pic.data = 3, mime, "MFTH Artwork", cov; a.add_picture(pic)
        a.save()
        chk = FLAC(path)
        ok = chk.get("MFTH_ID") == [mfth_id] and chk.get("ARTIST") == [ARTIST]
    else:
        a = MP3(path)
        if a.tags is None: a.add_tags()
        t = a.tags
        for k in [k for k in t.keys() if k.startswith("TXXX:MFTH_ID") or k.startswith("APIC")]: del t[k]
        t["TIT2"], t["TPE1"], t["TPE2"], t["TALB"], t["TCON"], t["TRCK"] = TIT2(encoding=3, text=title), TPE1(encoding=3, text=ARTIST), TPE2(encoding=3, text=ALBUM_ARTIST), TALB(encoding=3, text=album), TCON(encoding=3, text="Electronic"), TRCK(encoding=3, text=str(track_num))
        t["COMM"], t["TPUB"], t["TXXX:MFTH_ID"] = COMM(encoding=3, lang="eng", desc="", text=SIGNATURE), TPUB(encoding=3, text=PUBLISHER), TXXX(encoding=3, desc="MFTH_ID", text=mfth_id)
        if cov: t["APIC"] = APIC(encoding=3, mime=mime, type=3, desc="MFTH Artwork", data=cov)
        a.save()
        chk = MP3(path).tags
        ok = chk is not None and "TXXX:MFTH_ID" in chk and str(chk["TXXX:MFTH_ID"].text[0]) == mfth_id
    if not ok: raise RuntimeError(f"Métadonnées non vérifiées sur {path.name}")
    return {"verified": True, "mfth_id": mfth_id, "cover_embedded": bool(cov)}

def apply_multiband_midside_mastering(src, dst):
    fc = (
        "[0:a]highpass=f=24:poles=2,asplit=2[in_m][in_s];"
        "[in_m]pan=mono|c0=0.5*c0+0.5*c1,acrossover=split='120 900 5500':order=4th[ml][mlm][mhm][mh];"
        "[ml]acompressor=threshold=0.74:ratio=1.45:attack=35:release=220:knee=4:makeup=1.0[mlc];"
        "[mlm]acompressor=threshold=0.78:ratio=1.30:attack=25:release=180:knee=4:makeup=1.0,equalizer=f=280:t=q:w=1.0:g=-0.35[mlmc];"
        "[mhm]acompressor=threshold=0.80:ratio=1.20:attack=18:release=140:knee=4:makeup=1.0,equalizer=f=2800:t=q:w=0.9:g=0.20[mhmc];"
        "[mh]acompressor=threshold=0.82:ratio=1.15:attack=12:release=110:knee=3:makeup=1.0,highshelf=f=9500:g=0.35[mhc];"
        "[mlc][mlmc][mhmc][mhc]amix=inputs=4:weights='1 1 1 1':normalize=0[mo];"
        "[in_s]pan=mono|c0=0.5*c0-0.5*c1,highpass=f=130:poles=2,acrossover=split='900 5500':order=4th[slm][shm][sh];"
        "[slm]acompressor=threshold=0.82:ratio=1.20:attack=30:release=200:knee=4:makeup=1.0[slmc];"
        "[shm]acompressor=threshold=0.84:ratio=1.15:attack=20:release=150:knee=4:makeup=1.0[shmc];"
        "[sh]acompressor=threshold=0.85:ratio=1.15:attack=14:release=120:knee=3:makeup=1.0,highshelf=f=10000:g=0.30[shc];"
        "[slmc][shmc][shc]amix=inputs=3:weights='1 1 1':normalize=0[so];"
        "[mo][so]amerge=inputs=2,pan=stereo|c0=c0+c1|c1=c0-c1,equalizer=f=85:t=q:w=0.8:g=0.25[out]"
    )
    run_cmd(["ffmpeg", "-y", "-hide_banner", "-i", src, "-filter_complex", fc, "-map", "[out]", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", dst])

def normalize_two_pass(src, dst, target_lufs, tp_dbtp):
    m = measure_loudness(src, target_i=target_lufs, target_tp=tp_dbtp)
    raw = m.get("raw") or {}
    if not raw.get("input_i"): raise RuntimeError("loudnorm passe 1 impossible")
    lim = round(10 ** (tp_dbtp / 20), 6)
    af = f"loudnorm=I={target_lufs}:TP={tp_dbtp}:LRA={TARGET_LRA}:measured_I={raw['input_i']}:measured_TP={raw.get('input_tp', tp_dbtp)}:measured_LRA={raw.get('input_lra', TARGET_LRA)}:measured_thresh={raw.get('input_thresh', -24.0)}:offset={raw.get('target_offset', 0.0)}:linear=true:print_format=json,aresample=192000:resampler=soxr:precision=28,alimiter=limit={lim}:attack=5:release=75:level=0:latency=1,aresample=48000:resampler=soxr:precision=28"
    p = run_cmd(["ffmpeg", "-y", "-hide_banner", "-nostats", "-i", src, "-map", "0:a:0", "-vn", "-af", af, "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", dst], capture=True)
    ms = re.findall(r"\{\s*\"input_i\".*?\}", p.stderr or "", re.S)
    mode = json.loads(ms[-1]).get("normalization_type", "unknown") if ms else "unknown"
    return {"mode": mode, "pass1": {k: v for k, v in m.items() if k != "raw"}}

def gain_limit(src, dst, gain_db, max_tp):
    lim = round(10 ** (max_tp / 20), 6)
    af = f"volume={gain_db:.4f}dB,aresample=192000:resampler=soxr:precision=28,alimiter=limit={lim}:attack=3:release=60:level=0:latency=1,aresample=48000:resampler=soxr:precision=28"
    run_cmd(["ffmpeg", "-y", "-hide_banner", "-v", "error", "-i", src, "-map", "0:a:0", "-vn", "-af", af, "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", dst])

def encode_flac(src, dst): run_cmd(["ffmpeg", "-y", "-v", "error", "-i", src, "-af", "aresample=48000:resampler=soxr:precision=28", "-c:a", "flac", "-sample_fmt", "s32", "-bits_per_raw_sample", "24", "-compression_level", "8", dst])
def encode_mp3(src, dst): run_cmd(["ffmpeg", "-y", "-v", "error", "-i", src, "-c:a", "libmp3lame", "-b:a", "320k", "-ar", "48000", "-ac", "2", dst])
def wm_msg(mfth_id): return hashlib.sha256(f"{mfth_id}|{ARTIST}|{SIGNATURE}".encode()).hexdigest()[:32].lower()

def verify_wm(path, msg):
    cmp_ok = run_cmd(["audiowmark", "cmp", "--key", KEY, path, msg], capture=True, check=False).returncode == 0
    use_json = audiowmark_supports_json()
    cmd = ["audiowmark", "get", "--key", KEY] + (["--json"] if use_json else []) + [str(path)]
    gr = run_cmd(cmd, capture=True, check=False)
    txt = (gr.stdout or "") if use_json else ((gr.stdout or "") + "\n" + (gr.stderr or ""))
    found = None
    for m in re.finditer(r"[0-9a-fA-F]{32}", txt):
        if m.group(0).lower() == msg: found = msg; break
    return {"verified": bool(cmp_ok and found == msg), "cmp": cmp_ok, "get": found == msg}

def build_master(unmarked, dest, mfth_id, tol, work):
    msg = wm_msg(mfth_id); gain = 0.0; ceil = TRUE_PEAK_DBTP - 0.15
    for _ in range(MAX_CORRECTION_PASSES + 1):
        pre, wm = work / "m_pre.wav", work / "m_wm.wav"
        gain_limit(unmarked, pre, gain, ceil)
        run_cmd(["audiowmark", "add", "--key", KEY, pre, wm, msg])
        encode_flac(wm, dest)
        loud = measure_loudness(dest, MASTER_TARGET_LUFS, TRUE_PEAK_DBTP)
        wmc = verify_wm(dest, msg)
        tp, lufs = loud.get("true_peak_dbtp"), loud.get("integrated_lufs")
        if tp is not None and lufs is not None and tp <= TRUE_PEAK_DBTP and abs(lufs - MASTER_TARGET_LUFS) <= tol and wmc["verified"]:
            return loud, wmc
        if tp is not None and tp > TRUE_PEAK_DBTP: ceil = min(ceil - max(0.2, tp - TRUE_PEAK_DBTP + 0.15), TRUE_PEAK_DBTP - 0.25)
        if lufs is not None and abs(lufs - MASTER_TARGET_LUFS) > tol: gain += (MASTER_TARGET_LUFS - lufs)
    raise RuntimeError("MASTER_FINAL: échec validation.")

def build_export(src, dest, enc, label, target_lufs, tol, work):
    gain = 0.0; ceil = TRUE_PEAK_DBTP
    for _ in range(MAX_CORRECTION_PASSES + 1):
        tmp = work / f"{label}.wav"
        gain_limit(src, tmp, gain, ceil); enc(tmp, dest)
        loud = measure_loudness(dest, target_lufs, TRUE_PEAK_DBTP)
        tp, lufs = loud.get("true_peak_dbtp"), loud.get("integrated_lufs")
        if tp is not None and lufs is not None and tp <= TRUE_PEAK_DBTP and abs(lufs - target_lufs) <= tol:
            return tmp, loud
        if tp is not None and tp > TRUE_PEAK_DBTP: ceil = min(ceil - max(0.2, tp - TRUE_PEAK_DBTP + 0.15), TRUE_PEAK_DBTP - 0.2)
        if lufs is not None and abs(lufs - target_lufs) > tol: gain += (target_lufs - lufs)
    raise RuntimeError(f"{label}: échec validation.")

def process_track(source, album_name, track_num, tol, enable_pb, ref_file):
    if not verify_decode_integrity(source): raise RuntimeError(f"Source illisible: {source}")
    orig_probe = probe_audio(source)
    title, album = source.stem, album_name or source.stem
    cover = select_cover(title, album)
    mfth_id = allocate_next_id(); token = f"{mfth_id}_{safe_name(title)}"
    work = Path(tempfile.mkdtemp(prefix="mfth76_", dir=str(TEMP)))
    try:
        dec = work / "dec.wav"
        run_cmd(["ffmpeg", "-y", "-v", "error", "-i", source, "-map", "0:a:0", "-vn", "-ac", "2", "-ar", "48000", "-c:a", "pcm_s24le", dec])
        ess_pre = analyze_with_essentia(dec)
        pb = work / "pb.wav"; pb_info = apply_optional_pedalboard(dec, pb, enable_pb)
        enh = work / "enh.wav"; apply_multiband_midside_mastering(pb if pb_info.get("applied") else dec, enh)

        m_wav = work / "m_u.wav"; m_norm = normalize_two_pass(enh, m_wav, MASTER_TARGET_LUFS, TRUE_PEAK_DBTP)
        st_m, st_s, st_p, st_fp, st_r = work / f"{token}.flac", work / f"{token}_STREAM.flac", work / f"{token}_320.mp3", work / f"{token}_fp.json", work / f"{token}_report.json"
        m_loud, wm_info = build_master(m_wav, st_m, mfth_id, tol, work)
        m_meta = write_and_verify_metadata(st_m, title, album, track_num, mfth_id, cover); verify_flac_24bit(probe_audio(st_m), "MASTER")

        s_wav = work / "s_u.wav"; s_norm = normalize_two_pass(enh, s_wav, STREAM_TARGET_LUFS, TRUE_PEAK_DBTP)
        s_fin, s_loud = build_export(s_wav, st_s, encode_flac, "STREAM", STREAM_TARGET_LUFS, tol, work)
        s_meta = write_and_verify_metadata(st_s, title, album, track_num, mfth_id, cover); verify_flac_24bit(probe_audio(st_s), "STREAM")

        _, p_loud = build_export(s_fin, st_p, encode_mp3, "MP3", STREAM_TARGET_LUFS, tol, work)
        p_meta = write_and_verify_metadata(st_p, title, album, track_num, mfth_id, cover); verify_mp3_320(probe_audio(st_p))

        for fp in (st_m, st_s, st_p):
            if not verify_decode_integrity(fp): raise RuntimeError(f"Intégrité échouée: {fp.name}")

        fp_res = run_cmd(["fpcalc", "-json", st_m], capture=True)
        atomic_write_text(st_fp, fp_res.stdout)
        ess_post = analyze_with_essentia(st_m)
        spotify = evaluate_spotify_profile(m_loud, s_loud, p_loud)
        match = compare_with_reference_matchering(st_m, ref_file)

        dests = [(st_m, MASTER / f"{token}.flac"), (st_s, STREAM / f"{token}_STREAM.flac"), (st_p, MP3 / f"{token}_320.mp3"), (st_fp, FINGERPRINTS / f"{token}.json"), (st_r, REPORTS / f"{token}.json")]
        report = {"system": "MFTH V7.6", "date_utc": datetime.now(timezone.utc).isoformat(), "id": mfth_id, "title": title, "album": album, "original_audio": orig_probe, "master_loudness": {k: v for k, v in m_loud.items() if k != "raw"}, "streaming_loudness": {k: v for k, v in s_loud.items() if k != "raw"}, "mp3_loudness": {k: v for k, v in p_loud.items() if k != "raw"}, "spotify": spotify, "essentia_pre": ess_pre, "essentia_post": ess_post, "pedalboard": pb_info, "matchering": match, "watermark": wm_info, "metadata": {"master": m_meta, "stream": s_meta, "mp3": p_meta}, "tools_unavailable": [k for k, v in detect_optional_tools().items() if not v["available"]]}
        atomic_write_text(st_r, json.dumps(report, indent=2, ensure_ascii=False))
        for src_f, dst_f in dests: atomic_copy_file(src_f, dst_f)
        append_registry_row(REGISTRY, [mfth_id, title, album, track_num, "OK", dests[0][1], dests[3][1], dests[4][1], datetime.now(timezone.utc).isoformat()])
        print(f"OK {mfth_id} -> {dests[0][1]}")
        return report
    except Exception as exc:
        append_registry_row(FAILED_REGISTRY, [mfth_id, title, album, track_num, "FAILED", source, str(exc)[:300], datetime.now(timezone.utc).isoformat()])
        raise
    finally:
        shutil.rmtree(work, ignore_errors=True)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", type=Path); ap.add_argument("--album", type=str, default=""); ap.add_argument("--track", type=int, default=1)
    ap.add_argument("--lufs-tol", type=float, default=LUFS_TOLERANCE_LU); ap.add_argument("--enable-pedalboard", action="store_true"); ap.add_argument("--reference", type=Path, default=None)
    args = ap.parse_args()
    ensure_dirs(); check_dependencies(); verify_key_non_destructive()
    with LOCK.open("w") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            items = [(args.file, args.album, max(1, args.track))] if args.file else (
                [(p, "", 1) for p in sorted(INBOX_SINGLE.iterdir(), key=natural_key) if p.is_file() and p.suffix.lower() in AUDIO_EXTS] if INBOX_SINGLE.is_dir() else []
            ) + (
                [(p, f.name, i) for f in sorted(INBOX_ALBUM.iterdir(), key=natural_key) if f.is_dir() for i, p in enumerate(sorted(f.iterdir(), key=natural_key), 1) if p.is_file() and p.suffix.lower() in AUDIO_EXTS] if INBOX_ALBUM.is_dir() else []
            )
            if not items: print("INBOX vide."); return
            reps = [process_track(s, a, t, args.lufs_tol, args.enable_pedalboard, args.reference) for s, a, t in items]
            by_alb = {}
            for r in reps: by_alb.setdefault(r["album"], []).append(r["master_loudness"]["integrated_lufs"])
            for alb, vals in by_alb.items():
                if len(vals) > 1 and max(vals) - min(vals) > ALBUM_LUFS_SPREAD_WARN_LU:
                    print(f"[ALERTE ALBUM] {alb}: écart {round(max(vals)-min(vals), 2)} LU")
        finally: fcntl.flock(lf, fcntl.LOCK_UN)

if __name__ == "__main__":
    try: main()
    except Exception as e: print(f"ARRÊT DE SÉCURITÉ : {e}"); sys.exit(1)
