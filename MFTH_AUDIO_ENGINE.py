#!/usr/bin/env python3
"""MFTH Audio Engine — single verified 24-bit/48 kHz FLAC master workflow."""
from __future__ import annotations
import argparse, fcntl, hashlib, json, math, os, re, shutil, subprocess, sys, tempfile
from datetime import datetime, timezone
from pathlib import Path
from mfth_cli import MFTHConsole

HOME = Path.home()
ROOT = Path('/storage/emulated/0/MFTH')
SYSTEM = HOME / 'MFTH_SYSTEM'
KEY = SYSTEM / 'MFTH_SECRET.key'
COUNTER = SYSTEM / 'LAST_ID'
REGISTRY = SYSTEM / 'REGISTRY.tsv'
FAILED = SYSTEM / 'FAILED_REGISTRY.tsv'
LOCK = SYSTEM / '.MFTH_AUDIO_ENGINE_LOCK'
IN_SINGLE = ROOT / 'ENTREE' / 'SINGLES'
IN_ALBUM = ROOT / 'ENTREE' / 'ALBUMS'
COVERS = ROOT / 'COVERS'
OUT = ROOT / 'SORTIE'
MASTERS = OUT / 'MASTERS'
FINGERPRINTS = OUT / 'ACOUSTID_OUTBOX'
REPORTS = OUT / 'REPORTS'
TEMP = OUT / 'TEMP'
ARTIST = 'Mahmoud Zuine'
ALBUM_ARTIST = 'MFTH Studio'
SIGNATURE = 'MUSIC FROM THE HEART | Made in Morocco'
AUDIO_EXTS = {'.wav','.flac','.mp3','.aiff','.aif','.m4a','.ogg'}
IMAGE_EXTS = {'.jpg','.jpeg','.png','.webp'}
TARGET_LUFS = -13.0
TARGET_TP = -1.0
TOLERANCE = 0.3

def sanitize_error(error):
    """Masque les secrets et chemins locaux avant affichage ou journalisation."""
    message = str(error)
    for private_path in (str(KEY), str(SYSTEM), str(ROOT), str(HOME)):
        if private_path and private_path != "/":
            message = message.replace(private_path, "<chemin_prive>")
    patterns = [
        (r"(?i)\bBearer\s+\S+", "Bearer <masqué>"),
        (r"(?i)\b(?:gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{16,})\b", "<secret_masque>"),
        (r"(?i)(https?://)[^/@\s:]+:[^/@\s]+@", r"\1<identifiants_masques>@"),
        (r"(?i)\b(token|secret|password|api[_-]?key)\s*[:=]\s*[\"']?[^,\s;]+", r"\1=<masqué>"),
        (r"(?<![\w])/(?:home|storage/emulated/0|data/data/com\.termux/files/home)/[^\s,;]+", "<chemin_local>"),
    ]
    for pattern, replacement in patterns:
        message = re.sub(pattern, replacement, message)
    return message[:1500]


def say(s): print(s, flush=True)
def run(cmd, capture=False, check=True):
    p = subprocess.run([str(x) for x in cmd], stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
                       stderr=subprocess.PIPE, text=True)
    if check and p.returncode:
        raise RuntimeError((p.stderr or 'Commande échouée')[-2500:])
    return p

def require_tools():
    missing = [x for x in ('ffmpeg','ffprobe','fpcalc','audiowmark') if not shutil.which(x)]
    if missing: raise RuntimeError('Outils manquants : ' + ', '.join(missing))
    try: import mutagen  # noqa
    except ImportError: raise RuntimeError('Module Python mutagen absent.')
    if not KEY.is_file() or not os.access(KEY, os.R_OK) or KEY.stat().st_size == 0:
        raise RuntimeError(f'Clé MFTH absente ou illisible : {KEY}. Aucune clé ne sera créée ou remplacée.')

def require_compare_tools():
    missing = [x for x in ("ffmpeg", "ffprobe") if not shutil.which(x)]
    if missing:
        raise RuntimeError("Outils de comparaison manquants : " + ", ".join(missing))

def mkdirs():
    for p in (SYSTEM, IN_SINGLE, IN_ALBUM, COVERS, MASTERS, FINGERPRINTS, REPORTS, TEMP): p.mkdir(parents=True, exist_ok=True)

def atomic_text(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.mfth_', dir=str(path.parent))
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(content); f.flush(); os.fsync(f.fileno())
        os.replace(name, path)
    except Exception:
        Path(name).unlink(missing_ok=True); raise

def safe(s): return re.sub(r'[\\/:*?"<>|]+', '_', s).strip() or 'MFTH_TRACK'
def natural(p): return [int(x) if x.isdigit() else x.lower() for x in re.split(r'(\d+)', p.name)]
def append_row(path, values):
    path.parent.mkdir(parents=True, exist_ok=True)
    with (SYSTEM / '.MFTH_REGISTRY_LOCK').open('a+') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            with path.open('a', encoding='utf-8') as f:
                f.write('\t'.join(re.sub(r'[\t\r\n]+',' ',str(v)) for v in values)+'\n')
                f.flush(); os.fsync(f.fileno())
        finally: fcntl.flock(lock, fcntl.LOCK_UN)

def next_id():
    with (SYSTEM / '.MFTH_ID_LOCK').open('a+') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            old = 0
            if COUNTER.exists():
                m = re.search(r'\d+', COUNTER.read_text(errors='ignore'))
                if m: old = int(m.group())
            for path in (REGISTRY, FAILED):
                if path.exists():
                    for m in re.finditer(r'MFTH-?(\d+)', path.read_text(errors='ignore')): old = max(old, int(m.group(1)))
            new = old + 1
            atomic_text(COUNTER, str(new))
            return f'MFTH-{new:04d}'
        finally: fcntl.flock(lock, fcntl.LOCK_UN)

def sha256_file(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def source_tags(path):
    """Lit les tags sans modifier le fichier source."""
    p = run(["ffprobe", "-v", "error", "-show_entries",
             "format_tags:stream_tags", "-of", "json", path], True, False)
    if p.returncode:
        return {}
    data = json.loads(p.stdout or "{}")
    result = {}
    for key, value in (data.get("format") or {}).get("tags", {}).items():
        result[str(key).upper()] = str(value)
    for stream in data.get("streams") or []:
        for key, value in stream.get("tags", {}).items():
            result.setdefault(str(key).upper(), str(value))
    return result

def find_duplicate_source(source, digest):
    """Bloque une source déjà validée, par chemin ou empreinte SHA-256."""
    resolved = str(Path(source).resolve())
    for report_path in (REPORTS.glob("*.json") if REPORTS.exists() else ()):
        try:
            data = json.loads(report_path.read_text(encoding="utf-8"))
            old_source = data.get("source", "")
            same_path = old_source and str(Path(old_source).resolve()) == resolved
            if data.get("source_sha256") == digest or same_path:
                return {"report": str(report_path), "id": data.get("id")}
        except Exception:
            continue
    return None

def probe(path):
    p = run(['ffprobe','-v','error','-select_streams','a:0','-show_entries','stream=codec_name,sample_rate,channels,bits_per_sample,bits_per_raw_sample','-show_entries','format=duration','-of','json',path], True)
    d=json.loads(p.stdout); streams=d.get('streams') or []
    if not streams: raise RuntimeError('Aucun flux audio détecté.')
    s=streams[0]; bits=int(s.get('bits_per_raw_sample') or s.get('bits_per_sample') or 0)
    return {'codec':s.get('codec_name'),'sample_rate':int(s.get('sample_rate') or 0),'channels':int(s.get('channels') or 0),'bits':bits,'duration':float((d.get('format') or {}).get('duration') or 0)}

def integrity(path):
    result = run([
        'ffmpeg', '-v', 'error', '-xerror', '-i', path,
        '-map', '0:a:0', '-f', 'null', '-'
    ], True, False)
    return result.returncode == 0

def cover_for(title, album):
    imgs=sorted((p for p in COVERS.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS), key=natural) if COVERS.exists() else []
    norm=lambda s: re.sub(r'[^a-z0-9]+',' ',s.lower()).strip()
    for name in (album,title):
        hits=[p for p in imgs if norm(p.stem)==norm(name)]
        if len(hits)==1: return hits[0]
    # Safe fallback: choose an explicitly named MFTH/artist logo, never an arbitrary cover.
    logos=[p for p in imgs if any(k in norm(p.stem).split() for k in ('mfth','logo','artist'))]
    return logos[0] if len(logos)==1 else None

def loudness(path):
    p = run([
        'ffmpeg', '-hide_banner', '-nostats', '-i', path,
        '-af', f'loudnorm=I={TARGET_LUFS}:TP={TARGET_TP}:LRA=11:print_format=json',
        '-f', 'null', '-'
    ], True, False)

    if p.returncode != 0:
        raise RuntimeError("Échec FFmpeg pendant la mesure du loudness.")

    found = re.findall(r'\{\s*"input_i".*?\}', p.stderr or '', re.S)
    if not found:
        raise RuntimeError("Mesure LUFS impossible : données absentes.")

    try:
        data = json.loads(found[-1])
    except (ValueError, TypeError) as exc:
        raise RuntimeError("Mesure LUFS invalide : JSON illisible.") from exc

    values = {
        'integrated_lufs': _metric_number(data.get('input_i')),
        'true_peak_dbtp': _metric_number(data.get('input_tp')),
        'lra': _metric_number(data.get('input_lra'))
    }

    if any(value is None for value in values.values()):
        raise RuntimeError("Mesure LUFS invalide : valeur absente ou non finie.")

    return values

def _metric_number(value):
    try:
        number = float(value)
        return number if math.isfinite(number) else None
    except (TypeError, ValueError):
        return None

def _astats_measure(path, filters=""):
    chain = (filters + ",") if filters else ""
    p = run([
        "ffmpeg", "-hide_banner", "-nostats", "-v", "info",
        "-i", path, "-af", chain + "astats=metadata=0:reset=0",
        "-f", "null", "-"
    ], True, False)
    if p.returncode:
        return None
    log = p.stderr or ""
    number = r"(-?inf|[-+]?(?:\d+(?:\.\d*)?|\.\d+))"
    rms = re.findall(r"RMS level dB:\s*" + number, log, re.I)
    peak = re.findall(r"Peak level dB:\s*" + number, log, re.I)
    clipped = re.findall(r"Number of clipped samples:\s*([0-9.]+)", log, re.I)
    if not rms or not peak:
        return None
    channels = [_metric_number(x) for x in rms[:2]]
    return {
        "rms_dbfs": _metric_number(rms[-1]),
        "peak_dbfs": _metric_number(peak[-1]),
        "channel_rms_dbfs": channels,
        "clipped_samples": int(float(clipped[-1])) if clipped else None
    }

def signal_analysis(path, channels):
    warnings = []
    base = _astats_measure(path)
    result = {
        "method": "FFmpeg astats",
        "rms_dbfs": None,
        "peak_dbfs": None,
        "crest_factor_db": None,
        "clipped_samples": None,
        "stereo_correlation": None,
        "stereo_width_mid_side_db": None,
        "spectral_bands_rms_dbfs": {
            "low_20_250_hz": None,
            "mid_250_4000_hz": None,
            "high_4000_20000_hz": None
        },
        "warnings": warnings
    }
    if not base:
        warnings.append("Analyse astats indisponible.")
        return result

    result["rms_dbfs"] = base["rms_dbfs"]
    result["peak_dbfs"] = base["peak_dbfs"]
    result["clipped_samples"] = base["clipped_samples"]
    if base["rms_dbfs"] is not None and base["peak_dbfs"] is not None:
        result["crest_factor_db"] = round(
            base["peak_dbfs"] - base["rms_dbfs"], 3
        )

    if channels == 2:
        side = _astats_measure(path, "pan=mono|c0=FL-FR")
        mid = _astats_measure(path, "pan=mono|c0=FL+FR")
        lr = base.get("channel_rms_dbfs") or []
        if side and mid and len(lr) >= 2 and all(x is not None for x in lr):
            l = 10 ** (lr[0] / 20)
            r = 10 ** (lr[1] / 20)
            d = 10 ** (side["rms_dbfs"] / 20) if side["rms_dbfs"] is not None else None
            m = 10 ** (mid["rms_dbfs"] / 20) if mid["rms_dbfs"] is not None else None
            if d is not None and l > 0 and r > 0:
                result["stereo_correlation"] = round(
                    max(-1.0, min(1.0, (l*l + r*r - d*d) / (2*l*r))), 4
                )
            if d is not None and m is not None and m > 0:
                result["stereo_width_mid_side_db"] = round(
                    20 * math.log10(max(d, 1e-15) / m), 3
                )
        else:
            warnings.append("Mesures de corrélation ou Mid/Side indisponibles.")
    else:
        warnings.append("Mesures stéréo non applicables : le fichier n'est pas stéréo.")

    bands = {
        "low_20_250_hz": "highpass=f=20,lowpass=f=250",
        "mid_250_4000_hz": "highpass=f=250,lowpass=f=4000",
        "high_4000_20000_hz": "highpass=f=4000,lowpass=f=20000"
    }
    for label, filters in bands.items():
        measured = _astats_measure(path, filters)
        if measured:
            result["spectral_bands_rms_dbfs"][label] = measured["rms_dbfs"]
        else:
            warnings.append("Bande spectrale non mesurée : " + label)
    return result

def diagnose_signal(signal, loudness_data=None):
    """Diagnostic prudent des mesures audio ; aucune correction sonore."""
    observations, warnings, recommendations = [], [], []
    signal = signal if isinstance(signal, dict) else {}

    clipped = signal.get("clipped_samples")
    if isinstance(clipped, (int, float)) and clipped > 0:
        warnings.append({
            "code": "CLIPPED_SAMPLES_DETECTED",
            "severity": "warning",
            "evidence": {"clipped_samples": int(clipped)},
            "meaning": "Échantillons écrêtés détectés par la mesure.",
            "recommendation": "Écoute ciblée et vérification de la source."
        })
    elif clipped == 0:
        observations.append({
            "code": "NO_SAMPLE_CLIPPING_REPORTED",
            "severity": "info",
            "meaning": "Aucun échantillon écrêté signalé."
        })
    else:
        observations.append({
            "code": "CLIPPING_NOT_MEASURED",
            "severity": "unknown",
            "meaning": "Mesure de l'écrêtage indisponible."
        })

    crest = _metric_number(signal.get("crest_factor_db"))
    if crest is not None and crest < 6:
        observations.append({
            "code": "LOW_CREST_FACTOR", "severity": "info",
            "evidence": {"crest_factor_db": crest},
            "meaning": "Signal dense ; cela ne prouve pas un défaut."
        })
    elif crest is not None and crest > 20:
        observations.append({
            "code": "HIGH_CREST_FACTOR", "severity": "info",
            "evidence": {"crest_factor_db": crest},
            "meaning": "Écart crête/RMS important ; écouter les transitoires."
        })

    correlation = _metric_number(signal.get("stereo_correlation"))
    if correlation is not None and correlation < 0:
        warnings.append({
            "code": "NEGATIVE_STEREO_CORRELATION",
            "severity": "warning",
            "evidence": {"stereo_correlation": correlation},
            "meaning": "Risque possible de compatibilité mono.",
            "recommendation": "Contrôler le repli mono et écouter les passages concernés."
        })

    bands = signal.get("spectral_bands_rms_dbfs") or {}
    band_values = {
        key: _metric_number(bands.get(key))
        for key in (
            "low_20_250_hz",
            "mid_250_4000_hz",
            "high_4000_20000_hz"
        )
    }
    observations.append({
        "code": "SPECTRAL_BAND_LEVELS",
        "severity": "info" if all(v is not None for v in band_values.values()) else "unknown",
        "evidence": band_values,
        "meaning": "Mesures RMS par bandes larges ; elles ne suffisent pas à juger la balance tonale."
    })

    if loudness_data:
        lra = _metric_number(loudness_data.get("lra"))
        peak = _metric_number(loudness_data.get("true_peak_dbtp"))
        if lra is not None and lra < 4:
            observations.append({
                "code": "LOW_LRA_INFORMATIONAL",
                "severity": "info",
                "evidence": {"lra_lu": lra},
                "meaning": "LRA faible ; indicateur descriptif, jamais un rejet automatique."
            })
        if peak is not None and peak > -1.0:
            warnings.append({
                "code": "SOURCE_TRUE_PEAK_ABOVE_MINUS_1",
                "severity": "warning",
                "evidence": {"true_peak_dbtp": peak},
                "meaning": "True Peak source supérieur à -1 dBTP.",
                "recommendation": "Vérifier la marge et contrôler le fichier final."
            })

    if warnings:
        recommendations.append(
            "Écouter les zones signalées et confirmer les mesures avant intervention."
        )
    recommendations.append(
        "Aucune correction EQ, dynamique, saturation ou stéréo n'est appliquée."
    )

    return {
        "version": 1,
        "status": "review_recommended" if warnings else "measured_no_critical_warning",
        "observations": observations,
        "warnings": warnings,
        "recommendations": recommendations,
        "processing_decision": "NO_AUTOMATIC_PROCESSING",
        "limitations": [
            "Les mesures ne remplacent pas l'écoute critique.",
            "Les bandes larges ne constituent pas une référence de balance tonale.",
            "Le diagnostic ne juge pas la qualité artistique."
        ]
    }


def watermark_message(mid): return hashlib.sha256(f'{mid}|{ARTIST}|{SIGNATURE}'.encode()).hexdigest()[:32]
def add_and_verify_watermark(wav, flac, mid, gain_db=0.0):
    msg=watermark_message(mid); pre=wav.with_name('watermark_input.wav')
    conversion = ['ffmpeg', '-y', '-v', 'error', '-i', wav]
    if abs(gain_db) > 0.001:
        conversion += ['-af', f'volume={gain_db:.4f}dB']
    conversion += ['-ar', '48000', '-ac', '2', '-c:a', 'pcm_s24le', pre]
    run(conversion)
    run(['audiowmark','add','--key',KEY,pre,flac.with_suffix('.wm.wav'),msg])
    wm=flac.with_suffix('.wm.wav')
    run(['ffmpeg','-y','-v','error','-i',wm,'-ar','48000','-ac','2','-c:a','flac','-sample_fmt','s32','-bits_per_raw_sample','24','-compression_level','8',flac])
    cmp_ok=run(['audiowmark','cmp','--key',KEY,flac,msg],True,False).returncode==0
    get=run(['audiowmark','get','--key',KEY,flac],True,False)
    txt=(get.stdout or '')+'\n'+(get.stderr or '')
    get_ok=msg.lower() in txt.lower()
    wm.unlink(missing_ok=True); pre.unlink(missing_ok=True)
    if not (cmp_ok and get_ok): raise RuntimeError('Watermark MFTH non vérifié.')
    return {'verified':True,'payload_sha256_prefix':msg}

def tag_master(path,title,album,track,mid,cover):
    from mutagen.flac import FLAC, Picture
    audio=FLAC(path)
    # Préserver les extensions MFTH personnalisées, sans réutiliser un ancien ID.
    preserved_mfth = {
        key.upper(): list(values)
        for key, values in audio.items()
        if key.upper().startswith("MFTH_") and key.upper() != "MFTH_ID"
    }
    tags={'TITLE':title,'ARTIST':ARTIST,'ALBUMARTIST':ALBUM_ARTIST,'ALBUM':album,'PUBLISHER':'MFTH','GENRE':'Electronic','TRACKNUMBER':str(track),'COMMENT':SIGNATURE,'MFTH_ID':mid,'COPYRIGHT':'MFTH Studio'}
    tags['LABEL']='MFTH Studio'
    tags['PUBLISHER']='MFTH Studio'
    audio.clear()
    for k,v in tags.items(): audio[k]=v
    for key, values in preserved_mfth.items():
        audio[key] = values
    audio.clear_pictures()
    if cover:
        pic=Picture(); pic.type=3; pic.mime={'.jpg':'image/jpeg','.jpeg':'image/jpeg','.png':'image/png','.webp':'image/webp'}[cover.suffix.lower()]; pic.desc='MFTH Artwork'; pic.data=cover.read_bytes(); audio.add_picture(pic)
    audio.save(); check=FLAC(path)
    if check.get('MFTH_ID') != [mid] or check.get('ARTIST') != [ARTIST]: raise RuntimeError('Vérification des métadonnées échouée.')
    written = {k: (check.get(k) or [""])[0] for k in tags}
    if written.get("LABEL") != "MFTH Studio" or written.get("COMMENT") != SIGNATURE:
        raise RuntimeError("Vérification de l’identité MFTH échouée.")
    return {"verified": True, "cover_embedded": bool(cover),
            "cover_path": str(cover) if cover else None,
            "written_tags": written}


def compare_masters(file_a, file_b):
    """Comparaison technique en lecture seule des deux fichiers."""
    a, b = Path(file_a).expanduser(), Path(file_b).expanduser()
    if not a.is_file() or not b.is_file():
        raise RuntimeError("Les deux fichiers à comparer doivent exister.")
    if a.resolve() == b.resolve():
        raise RuntimeError("Choisissez deux fichiers différents.")
    if not integrity(a) or not integrity(b):
        raise RuntimeError("Un des fichiers échoue au contrôle de décodage.")

    ia, ib = probe(a), probe(b)
    la, lb = loudness(a), loudness(b)
    aa = signal_analysis(a, ia["channels"])
    ab = signal_analysis(b, ib["channels"])

    result = {
        "mode": "COMPARISON_READ_ONLY",
        "date_utc": datetime.now(timezone.utc).isoformat(),
        "file_a": str(a), "file_b": str(b),
        "sha256_a": sha256_file(a), "sha256_b": sha256_file(b),
        "a": {"info": ia, "loudness": la, "signal": aa},
        "b": {"info": ib, "loudness": lb, "signal": ab},
        "same_duration": abs(ia["duration"] - ib["duration"]) <= 0.05,
        "same_sample_rate": ia["sample_rate"] == ib["sample_rate"],
        "same_channels": ia["channels"] == ib["channels"],
        "read_only": True
    }
    report_name = "COMPARISON_" + datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f") + ".json"
    result["comparison_report"] = str(REPORTS / report_name)
    atomic_text(REPORTS / report_name, json.dumps(result, ensure_ascii=False, indent=2))
    return result

def _display_metric(value, unit=""):
    if value is None:
        return "non mesuré"
    return f"{value:.2f}{unit}"

def print_comparison(result):
    a, b = result["a"], result["b"]
    say("\nMFTH — COMPARAISON EN LECTURE SEULE")
    say("A : " + result["file_a"])
    say("B : " + result["file_b"])

    for key, label in [
        ("codec", "Codec"), ("sample_rate", "Fréquence"),
        ("bits", "Profondeur"), ("channels", "Canaux"),
        ("duration", "Durée")
    ]:
        av, bv = a["info"].get(key), b["info"].get(key)
        if key == "duration":
            av, bv = f"{av:.2f} s", f"{bv:.2f} s"
        say(f"{label:<25} A: {av} | B: {bv}")

    say("\nLOUDNESS")
    for key, label, unit in [
        ("integrated_lufs", "LUFS intégré", " LUFS"),
        ("true_peak_dbtp", "True Peak", " dBTP"),
        ("lra", "LRA", " LU")
    ]:
        say(f"{label:<25} A: {_display_metric(a['loudness'][key], unit)} | B: {_display_metric(b['loudness'][key], unit)}")

    say("\nANALYSE DU SIGNAL")
    for key, label, unit in [
        ("rms_dbfs", "RMS", " dBFS"),
        ("peak_dbfs", "Crête échantillon", " dBFS"),
        ("crest_factor_db", "Facteur de crête", " dB"),
        ("clipped_samples", "Échantillons écrêtés", ""),
        ("stereo_correlation", "Corrélation stéréo", ""),
        ("stereo_width_mid_side_db", "Largeur Mid/Side", " dB")
    ]:
        av = a["signal"].get(key)
        bv = b["signal"].get(key)
        if key == "clipped_samples":
            fa = "non mesuré" if av is None else str(av)
            fb = "non mesuré" if bv is None else str(bv)
        else:
            fa, fb = _display_metric(av, unit), _display_metric(bv, unit)
        say(f"{label:<25} A: {fa} | B: {fb}")

    say("\nÉQUILIBRE SPECTRAL — RMS PAR BANDE")
    for key, label in [
        ("low_20_250_hz", "Graves 20–250 Hz"),
        ("mid_250_4000_hz", "Médiums 250–4000 Hz"),
        ("high_4000_20000_hz", "Aigus 4–20 kHz")
    ]:
        av = a["signal"]["spectral_bands_rms_dbfs"].get(key)
        bv = b["signal"]["spectral_bands_rms_dbfs"].get(key)
        say(f"{label:<25} A: {_display_metric(av, ' dBFS')} | B: {_display_metric(bv, ' dBFS')}")

    for label, info in [("A", a["info"]), ("B", b["info"])]:
        valid = info["codec"] == "flac" and info["sample_rate"] == 48000 and info["bits"] == 24 and info["channels"] == 2
        say(f"Conformité format {label} : " + ("FLAC 24/48 stéréo" if valid else "hors spécification"))

    say("SHA-256 A : " + result["sha256_a"][:16] + "…")
    say("SHA-256 B : " + result["sha256_b"][:16] + "…")
    say("Rapport : " + result["comparison_report"])
    say("Aucun master, registre ou identifiant MFTH n’a été modifié.")

def process(source, album='', track=1, ui=None):
    say(f'Analyse : {source.name}')
    mid = None
    work = None
    published = []
    title = source.stem
    album = album or title
    try:
        if not integrity(source):
            raise RuntimeError('Fichier source illisible ou décodage incomplet.')
        original = probe(source)
        original_tags = source_tags(source)
        source_digest = sha256_file(source)
        source_loudness = loudness(source)
        source_signal = signal_analysis(source, original["channels"])
        source_diagnosis = diagnose_signal(source_signal, source_loudness)
        duplicate = find_duplicate_source(source, source_digest)
        if duplicate:
            raise RuntimeError(
                f"SOURCE DÉJÀ TRAITÉE : ID {duplicate.get('id') or 'historique inconnu'} ; "
                f"rapport {duplicate['report']}. Aucun nouvel ID attribué."
            )
        title = (original_tags.get("TITLE") or title).strip() or title
        album = (original_tags.get("ALBUM") or album or title).strip()
        try:
            track = int((original_tags.get("TRACKNUMBER") or str(track)).split("/")[0])
        except (TypeError, ValueError):
            pass
        if ui:
            ui.info("ANALYSE DE LA SOURCE", {
                "Codec": original["codec"],
                "Fréquence": f'{original["sample_rate"]} Hz',
                "Profondeur": f'{original["bits"]} bits',
                "Canaux": original["channels"],
                "Durée": f'{original["duration"]:.2f} secondes',
                "Taille": f'{source.stat().st_size / 1048576:.2f} MiB',
            })
        mid = next_id()
        token = f'{mid}_{safe(title)}'
        work = Path(tempfile.mkdtemp(prefix='mfth_', dir=TEMP))
        wav = work / 'decoded.wav'
        mastered = work / 'mastered.wav'
        out = work / (token + '.flac')

        if ui:
            ui.stage(1, 6, "DÉCODAGE AUDIO", "Conversion vers PCM 24-bit / 48 kHz / stéréo.")
        else:
            say('1/6 — Décodage audio 24-bit / 48 kHz')
        run(['ffmpeg','-y','-v','error','-i',source,'-map','0:a:0','-vn','-ac','2','-ar','48000','-c:a','pcm_s24le',wav])

        if ui:
            ui.stage(2, 6, "TRAITEMENT ET NORMALISATION", "Filtrage léger, compression et cible de loudness.")
        else:
            say('2/6 — Traitement et normalisation')
        run(['ffmpeg','-y','-v','error','-i',wav,'-af','highpass=f=24,acompressor=threshold=0.85:ratio=1.15:attack=25:release=180,loudnorm=I=-13:TP=-1.15:LRA=11:linear=true','-ar','48000','-ac','2','-c:a','pcm_s24le',mastered])

        if ui:
            ui.stage(3, 6, "MASTER FLAC ET WATERMARK", "Création du FLAC, insertion et vérification du watermark.")
        else:
            say('3/6 — Création du master FLAC et watermark')

        wm = add_and_verify_watermark(mastered, out, mid)
        lufs = loudness(out)

        # Correction de niveau mesurée sur le FLAC réellement produit.
        # Chaque reprise repart du WAV masterisé et réinsère le watermark.
        for attempt in range(3):
            lufs_ok = abs(lufs["integrated_lufs"] - TARGET_LUFS) <= TOLERANCE
            peak_ok = lufs["true_peak_dbtp"] <= TARGET_TP + TOLERANCE
            if lufs_ok and peak_ok:
                break

            if attempt == 2:
                raise RuntimeError(
                    f"QC loudness toujours hors tolérance après 3 mesures : {lufs}"
                )

            gain_lufs = TARGET_LUFS - lufs["integrated_lufs"]
            gain_peak = (TARGET_TP - 0.15) - lufs["true_peak_dbtp"]
            correction = max(-3.0, min(3.0, min(gain_lufs, gain_peak)))

            if ui:
                ui.info("CORRECTION AUTOMATIQUE QC", {
                    "Tentative": f"{attempt + 1}/2",
                    "LUFS mesuré": f'{lufs["integrated_lufs"]:.2f}',
                    "True Peak": f'{lufs["true_peak_dbtp"]:.2f} dBTP',
                    "Gain correctif": f"{correction:+.2f} dB",
                })

            wm = add_and_verify_watermark(mastered, out, mid, gain_db=correction)
            lufs = loudness(out)

        if ui:
            ui.stage(4, 6, "MÉTADONNÉES ET POCHETTE", "Écriture des tags MFTH et intégration de la pochette.")
        else:
            say('4/6 — Métadonnées et pochette')
        cover = cover_for(title,album)
        meta = tag_master(out,title,album,track,mid,cover)
        info = probe(out)
        if ui:
            ui.info("MASTER PRODUIT", {
                "Codec": info["codec"],
                "Fréquence": f'{info["sample_rate"]} Hz',
                "Profondeur": f'{info["bits"]} bits',
                "Canaux": info["channels"],
                "Durée": f'{info["duration"]:.2f} secondes',
                "Loudness": f'{lufs["integrated_lufs"]:.2f} LUFS',
                "True Peak": f'{lufs["true_peak_dbtp"]:.2f} dBTP',
            })
        if info['codec']!='flac' or info['sample_rate']!=48000 or info['bits']!=24 or info['channels']!=2:
            raise RuntimeError(f'Master invalide : {info}')
        if not integrity(out):
            raise RuntimeError('Contrôle de décodage du master échoué.')
        if ui:
            ui.compare(original, info, lufs)

        if ui:
            ui.stage(5, 6, "EMPREINTE CHROMAPRINT / ACOUSTID", "Calcul local de l'empreinte ; aucune identification en ligne n'est supposée.")
        else:
            say('5/6 — Empreinte Chromaprint / AcoustID')
        fp = run(['fpcalc','-json',out],True)
        fpdata = json.loads(fp.stdout)
        if not fpdata.get('fingerprint') or float(fpdata.get('duration') or 0)<=0:
            raise RuntimeError('Empreinte Chromaprint invalide.')

        report = {
            'engine':'MFTH_AUDIO_ENGINE',
            'date_utc':datetime.now(timezone.utc).isoformat(),
            'id':mid,'artist':ARTIST,'title':title,'album':album,
            'source':str(source),'source_sha256':source_digest,'source_info':original,
            'source_tags':original_tags,
            'source_loudness':source_loudness,
            'source_signal_analysis':source_signal,
            'source_diagnosis':source_diagnosis,
            'metadata_audit':{
                'source_fields_read':len(original_tags),
                'master_policy':'Liste blanche MFTH ; les tags source ne sont pas copiés automatiquement.',
                'fields_not_carried_forward':sorted(set(original_tags)-{'TITLE','ALBUM','TRACKNUMBER'})
            },
            'dsp':{
                'chain':'highpass=f=24,acompressor=threshold=0.85:ratio=1.15:attack=25:release=180,loudnorm=I=-13:TP=-1.15:LRA=11:linear=true',
                'target_lufs':TARGET_LUFS,'target_true_peak_dbtp':TARGET_TP,'tolerance_lu':TOLERANCE
            },
            'master':str(MASTERS/(token+'.flac')),
            'master_info':info,'loudness':lufs,'watermark':wm,
            'metadata':meta,'fingerprint_verified':True,
            'cover':str(cover) if cover else None
        }
        dest_master = MASTERS/(token+'.flac')
        dest_fp = FINGERPRINTS/(token+'.json')
        dest_report = REPORTS/(token+'.json')
        staged = [
            (out,dest_master),
            (work/'fingerprint.json',dest_fp),
            (work/'report.json',dest_report)
        ]
        staged[1][0].write_text(json.dumps(fpdata,ensure_ascii=False,indent=2),encoding='utf-8')
        staged[2][0].write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')

        for src,dst in staged:
            if dst.exists():
                raise RuntimeError(f'Destination déjà existante, aucune écriture : {dst.name}')
        for src,dst in staged:
            dst.parent.mkdir(parents=True,exist_ok=True)
            os.replace(src,dst)
            published.append(dst)

        append_row(REGISTRY,[mid,title,album,track,'SUCCESS',dest_master,dest_fp,dest_report,datetime.now(timezone.utc).isoformat()])
        if ui:
            ui.success(dest_master)
        else:
            say(f'6/6 — VALIDÉ : {dest_master}')
        return report

    except Exception as exc:
        for item in reversed(published):
            item.unlink(missing_ok=True)
        append_row(FAILED,[mid or 'UNASSIGNED',title,album,track,'FAILED',str(source),sanitize_error(exc)[:500],datetime.now(timezone.utc).isoformat()])
        raise

    finally:
        if work is not None:
            shutil.rmtree(work,ignore_errors=True)


def _mfth_collect_original(args):
    if args.file: return [(args.file,args.album,args.track)]
    items=[]
    if IN_SINGLE.exists(): items += [(p,'',1) for p in sorted(IN_SINGLE.iterdir(),key=natural) if p.is_file() and p.suffix.lower() in AUDIO_EXTS]
    if IN_ALBUM.exists():
        for folder in sorted((p for p in IN_ALBUM.iterdir() if p.is_dir()),key=natural):
            items += [(p,folder.name,i) for i,p in enumerate(sorted(folder.iterdir(),key=natural),1) if p.is_file() and p.suffix.lower() in AUDIO_EXTS]
    return items


def collect(args):
    """Collecte les entrées ; --file reste strictement limité au fichier demandé."""
    if args.file:
        return _mfth_collect_original(args)
    items = _mfth_collect_original(args)
    seen = set()
    for item in items:
        try:
            seen.add(str(Path(item[0]).resolve()))
        except Exception:
            pass

    extensions = {".wav", ".wave", ".flac", ".mp3", ".m4a", ".aac", ".ogg", ".opus", ".aiff", ".aif"}
    roots = [
        (ROOT / "SINGLES", ""),
        (ROOT / "ALBUMS", None),
    ]
    for folder, album_name in roots:
        if not folder.is_dir():
            continue
        if album_name is None:
            groups = sorted((p for p in folder.iterdir() if p.is_dir()), key=lambda p:p.name.casefold())
            for group in groups:
                tracks = sorted((p for p in group.rglob("*") if p.is_file() and p.suffix.lower() in extensions), key=lambda p:str(p).casefold())
                for number, path in enumerate(tracks, 1):
                    key = str(path.resolve())
                    if key not in seen:
                        items.append((path, group.name, number))
                        seen.add(key)
        else:
            tracks = sorted((p for p in folder.rglob("*") if p.is_file() and p.suffix.lower() in extensions), key=lambda p:str(p).casefold())
            for number, path in enumerate(tracks, 1):
                key = str(path.resolve())
                if key not in seen:
                    items.append((path, album_name, number))
                    seen.add(key)
    return items

def main():
    ap=argparse.ArgumentParser(description='MFTH Audio Engine — un seul master FLAC vérifié par morceau')
    ap.add_argument('--file',type=Path); ap.add_argument('--album',default=''); ap.add_argument('--track',type=int,default=1)
    ap.add_argument('--check',action='store_true',help='Vérifier les dépendances et les dossiers sans traiter de morceau')
    ap.add_argument('--no-color',action='store_true',help='Désactiver les couleurs du terminal')
    ap.add_argument('--non-interactive',action='store_true',help='Exécution sans interaction utilisateur')
    ap.add_argument('--compare',nargs=2,metavar=('FICHIER_A','FICHIER_B'),help='Comparer deux masters en lecture seule')
    args=ap.parse_args(); ui=MFTHConsole(disabled=args.no_color)
    ui.banner()
    if args.compare:
        require_compare_tools()
        result=compare_masters(*args.compare)
        print_comparison(result)
        return
    mkdirs()
    if args.check:
        require_tools()
        say('MFTH Audio Engine : dépendances, clé et dossiers vérifiés.')
        return
    require_tools()
    with LOCK.open('a+') as lock:
        try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError: raise RuntimeError('Une autre instance MFTH est déjà active.')
        try:
            items=collect(args)
            if not items: say(f'Aucun audio trouvé. Déposez les morceaux dans {IN_SINGLE} ou {IN_ALBUM}.'); return
            success_count = 0
            failure_count = 0
            for i,(src,album,track) in enumerate(items,1):
                ui.track(i,len(items),src.name)
                try:
                    process(src,album,track,ui=ui)
                    success_count += 1
                except Exception as e:
                    failure_count += 1
                    ui.failure(src.name,sanitize_error(e))
            ui.summary(len(items), success_count, failure_count)
            if failure_count:
                raise SystemExit(2)
        finally: fcntl.flock(lock,fcntl.LOCK_UN)

if __name__=='__main__':
    try: main()
    except Exception as exc:
        console = MFTHConsole()
        print(console.paint(console.RED, f'ARRÊT DE SÉCURITÉ : {sanitize_error(exc)}'), flush=True)
        sys.exit(1)
