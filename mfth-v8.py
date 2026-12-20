#!/usr/bin/env python3
# MFTH AUDIO SYSTEM V8 — Safe independent mastering pipeline
import os, sys, json, re, math, shutil, hashlib, subprocess, tempfile, fcntl
from pathlib import Path
from datetime import datetime, timezone

HOME = Path.home()
ROOT = Path("/storage/emulated/0/MFTH")
SYSTEM = HOME / "MFTH_SYSTEM"
V8 = ROOT / "V8"
MASTER = V8 / "MASTER_FINAL"
STREAM = V8 / "STREAMING"
MP3 = V8 / "MP3_320"
REPORTS = V8 / "REPORTS"
FINGERPRINTS = V8 / "ACOUSTID_OUTBOX"
TEMP = V8 / "TEMP"
SINGLES = ROOT / "V3/INBOX/SINGLES"
ALBUMS = ROOT / "V3/INBOX/ALBUMS"
COVERS = ROOT / "COVERS"

COUNTER = SYSTEM / "V8_LAST_ID"
REGISTRY = SYSTEM / "V8_REGISTRY.tsv"
FAILED = SYSTEM / "V8_FAILED.tsv"
LOCK = SYSTEM / ".MFTH_V8_LOCK"

ARTIST = "Mahmoud Zuine"
ALBUM_ARTIST = "MFTH Studio"
SIGNATURE = "MUSIC FROM THE HEART | Made in Morocco"
AUDIO = {".wav", ".flac", ".mp3", ".aiff", ".aif", ".m4a", ".ogg"}
IMAGES = {".jpg", ".jpeg", ".png", ".webp"}

MASTER_LUFS = -13.0
STREAM_LUFS = -14.0
TRUE_PEAK = -1.0
LRA = 11.0

def run(cmd, capture=False, check=True):
    p = subprocess.run([str(x) for x in cmd],
        stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
        stderr=subprocess.PIPE, text=True)
    if check and p.returncode:
        raise RuntimeError("Commande échouée:\n" + " ".join(map(str, cmd))
                           + "\n" + (p.stderr or "")[-2500:])
    return p

def require_tools():
    missing = [x for x in ("ffmpeg", "ffprobe", "fpcalc") if not shutil.which(x)]
    if missing:
        raise RuntimeError("Outils manquants : " + ", ".join(missing))
    try:
        import mutagen
    except ImportError:
        raise RuntimeError("Mutagen absent. Lance : pip install mutagen")

def dirs():
    for p in (SYSTEM, MASTER, STREAM, MP3, REPORTS, FINGERPRINTS, TEMP):
        p.mkdir(parents=True, exist_ok=True)

def safe_name(s):
    s = re.sub(r'[\\/:*?"<>|]+', "_", str(s)).strip(" .")
    return s or "MFTH_TRACK"

def file_hash(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()

def next_id():
    with LOCK.open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            n = 0
            if COUNTER.exists():
                try: n = int(COUNTER.read_text().strip())
                except Exception: n = 0
            for reg in (REGISTRY, FAILED):
                if reg.exists():
                    for m in re.findall(r"MFTH(\d+)", reg.read_text(errors="ignore")):
                        n = max(n, int(m))
            n += 1
            tmp = COUNTER.with_suffix(".tmp")
            tmp.write_text(str(n))
            os.replace(tmp, COUNTER)
            return f"MFTH{n:06d}"
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)

def add_registry(path, fields):
    line = "\t".join(str(x).replace("\t", " ").replace("\n", " ")
                     for x in fields) + "\n"
    with LOCK.open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            with path.open("a", encoding="utf-8") as f:
                f.write(line)
                f.flush()
                os.fsync(f.fileno())
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)

def loudness(path, target):
    af = f"loudnorm=I={target}:TP={TRUE_PEAK}:LRA={LRA}:print_format=json"
    p = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path,
             "-map", "0:a:0", "-af", af, "-f", "null", "-"],
            capture=True, check=False)
    matches = re.findall(r'\{\s*"input_i".*?\}', p.stderr or "", re.S)
    if p.returncode or not matches:
        raise RuntimeError("Mesure EBU R128 impossible : " + (p.stderr or "")[-1200:])
    d = json.loads(matches[-1])
    def number(k):
        try:
            x = float(d[k])
            return x if math.isfinite(x) else None
        except Exception:
            return None
    if number("input_i") is None or number("input_tp") is None:
        raise RuntimeError("Mesures LUFS/True Peak invalides.")
    return d

def normalize(src, dest, target):
    m = loudness(src, target)
    args = [
        f"I={target}", f"TP={TRUE_PEAK}", f"LRA={LRA}",
        f"measured_I={m['input_i']}",
        f"measured_TP={m['input_tp']}",
        f"measured_LRA={m['input_lra']}",
        f"measured_thresh={m['input_thresh']}",
        f"offset={m['target_offset']}",
        "linear=true", "print_format=json"
    ]
    af = ("loudnorm=" + ":".join(args)
          + ",aresample=192000:resampler=soxr:precision=28"
          + ",aresample=48000:resampler=soxr:precision=28")
    p = run(["ffmpeg", "-y", "-hide_banner", "-nostats", "-i", src,
             "-map", "0:a:0", "-vn", "-sn", "-dn", "-af", af,
             "-ar", "48000", "-c:a", "pcm_s24le", dest],
            capture=True, check=False)
    if p.returncode or not Path(dest).is_file() or Path(dest).stat().st_size < 4096:
        raise RuntimeError("Échec export FLAC intermédiaire : " + (p.stderr or "")[-1500:])
    return {"input_loudness": m, "ffmpeg_log": (p.stderr or "")[-1800:]}

def probe(path):
    p = run(["ffprobe", "-v", "error", "-select_streams", "a:0",
        "-show_entries", "stream=codec_name,sample_rate,channels,bits_per_raw_sample,bits_per_sample,bit_rate",
        "-show_entries", "format=duration,bit_rate", "-of", "json", path], capture=True)
    d = json.loads(p.stdout)
    if not d.get("streams"):
        raise RuntimeError("Aucun flux audio dans " + str(path))
    s = d["streams"][0]
    return {
        "codec": s.get("codec_name"),
        "sample_rate": int(s.get("sample_rate") or 0),
        "channels": int(s.get("channels") or 0),
        "bits": int(s.get("bits_per_raw_sample") or s.get("bits_per_sample") or 0),
        "bitrate": s.get("bit_rate") or (d.get("format") or {}).get("bit_rate"),
        "duration": float((d.get("format") or {}).get("duration") or 0)
    }

def verify_flac(path, label):
    p = probe(path)
    if p["codec"] != "flac" or p["sample_rate"] != 48000 or p["bits"] != 24:
        raise RuntimeError(f"{label} invalide : {p}. FLAC 24-bit/48 kHz attendu.")
    decode = run(["ffmpeg", "-v", "error", "-i", path, "-f", "null", "-"],
                 capture=True, check=False)
    if decode.returncode or (decode.stderr or "").strip():
        raise RuntimeError(f"Décodage de vérification échoué : {label}")
    return p

def verify_mp3(path):
    p = probe(path)
    br = int(p["bitrate"] or 0) / 1000
    if p["codec"] != "mp3" or p["sample_rate"] != 48000 or p["channels"] != 2 or not 310 <= br <= 330:
        raise RuntimeError(f"MP3 invalide : {p}. MP3 stéréo 320 kbps/48 kHz attendu.")
    decode = run(["ffmpeg", "-v", "error", "-i", path, "-f", "null", "-"],
                 capture=True, check=False)
    if decode.returncode or (decode.stderr or "").strip():
        raise RuntimeError("Décodage MP3 de vérification échoué.")
    return p

def cover_for(title, album):
    if not COVERS.is_dir():
        return None
    files = [p for p in COVERS.iterdir()
             if p.is_file() and p.suffix.lower() in IMAGES]
    def norm(s):
        return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()
    for label in (album, title):
        key = norm(label)
        if key:
            found = [p for p in files if norm(p.stem) == key]
            if len(found) == 1:
                return found[0]
    # Pas de correspondance certaine : ne pas intégrer une mauvaise pochette.
    return None

def tag_file(path, title, album, track, mfth_id, cover):
    from mutagen.flac import FLAC, Picture
    from mutagen.id3 import (APIC, COMM, TALB, TCON, TIT2, TPE1,
                             TPE2, TPUB, TRCK, TXXX)
    from mutagen.mp3 import MP3
    ext = path.suffix.lower()
    if ext == ".flac":
        a = FLAC(path)
        a["TITLE"] = title
        a["ARTIST"] = ARTIST
        a["ALBUMARTIST"] = ALBUM_ARTIST
        a["ALBUM"] = album
        a["TRACKNUMBER"] = str(track)
        a["GENRE"] = "Electronic"
        a["PUBLISHER"] = "MFTH"
        a["COPYRIGHT"] = "MFTH Studio"
        a["COMMENT"] = SIGNATURE
        a["MFTH_ID"] = mfth_id
        a.clear_pictures()
        if cover:
            pic = Picture()
            pic.type = 3
            pic.mime = "image/png" if cover.suffix.lower() == ".png" else (
                "image/webp" if cover.suffix.lower() == ".webp" else "image/jpeg")
            pic.desc = "MFTH Studio Artwork"
            pic.data = cover.read_bytes()
            a.add_picture(pic)
        a.save()
        c = FLAC(path)
        if c.get("MFTH_ID") != [mfth_id] or c.get("TITLE") != [title]:
            raise RuntimeError("Vérification tags FLAC échouée.")
    elif ext == ".mp3":
        a = MP3(path)
        if a.tags is None: a.add_tags()
        t = a.tags
        for k in list(t.keys()):
            if k.startswith("APIC") or k.startswith("TXXX:MFTH_ID"):
                del t[k]
        t["TIT2"] = TIT2(encoding=3, text=title)
        t["TPE1"] = TPE1(encoding=3, text=ARTIST)
        t["TPE2"] = TPE2(encoding=3, text=ALBUM_ARTIST)
        t["TALB"] = TALB(encoding=3, text=album)
        t["TCON"] = TCON(encoding=3, text="Electronic")
        t["TRCK"] = TRCK(encoding=3, text=str(track))
        t["TPUB"] = TPUB(encoding=3, text="MFTH")
        t["COMM"] = COMM(encoding=3, lang="eng", desc="", text=SIGNATURE)
        t["TXXX:MFTH_ID"] = TXXX(encoding=3, desc="MFTH_ID", text=mfth_id)
        if cover:
            mime = "image/png" if cover.suffix.lower() == ".png" else (
                "image/webp" if cover.suffix.lower() == ".webp" else "image/jpeg")
            t["APIC"] = APIC(encoding=3, mime=mime, type=3,
                             desc="MFTH Studio Artwork", data=cover.read_bytes())
        a.save()
        c = MP3(path).tags
        if not c or "TXXX:MFTH_ID" not in c:
            raise RuntimeError("Vérification tags MP3 échouée.")
    else:
        raise RuntimeError("Format de tag non pris en charge : " + ext)

def fingerprint(path, mfth_id):
    p = run(["fpcalc", "-json", path], capture=True, check=False)
    if p.returncode:
        return {"available": False, "reason": (p.stderr or "")[-500:]}
    try:
        d = json.loads(p.stdout)
        return {"available": True, "duration": d.get("duration"),
                "fingerprint": d.get("fingerprint"), "mfth_id": mfth_id}
    except Exception:
        # Certaines versions de fpcalc n'émettent pas de JSON.
        text = (p.stdout or "").strip()
        duration = re.search(r"DURATION=(\d+)", text)
        fp = re.search(r"FINGERPRINT=(.+)", text)
        if not fp:
            return {"available": False, "reason": "Sortie fpcalc non reconnue."}
        return {"available": True, "duration": int(duration.group(1)) if duration else None,
                "fingerprint": fp.group(1).strip(), "mfth_id": mfth_id}

def process(src, track):
    title = src.stem
    album = src.parent.name or "MFTH"
    name = safe_name(title)
    destinations = [MASTER / (name + ".flac"),
                    STREAM / (name + ".flac"),
                    MP3 / (name + ".mp3")]
    for d in destinations:
        if d.exists():
            raise RuntimeError("Destination déjà existante : " + str(d) +
                               ". Aucun fichier ne sera écrasé.")
    mfth_id = next_id()
    work = Path(tempfile.mkdtemp(prefix="v8_", dir=TEMP))
    staged = [work / "master.flac", work / "stream.flac", work / "stream.mp3"]
    committed = []
    try:
        print(f"\nPISTE : {src.name}\nID : {mfth_id}")
        cover = cover_for(title, album)
        a = normalize(src, staged[0], MASTER_LUFS)
        b = normalize(src, staged[1], STREAM_LUFS)
        verify_flac(staged[0], "MASTER")
        verify_flac(staged[1], "STREAMING")
        run(["ffmpeg", "-y", "-hide_banner", "-i", staged[1],
             "-map", "0:a:0", "-vn", "-c:a", "libmp3lame",
             "-b:a", "320k", "-ar", "48000", "-ac", "2", staged[2]])
        verify_mp3(staged[2])
        for f in staged:
            tag_file(f, title, album, track, mfth_id, cover)
        # Contrôle après écriture des métadonnées.
        verify_flac(staged[0], "MASTER TAGUÉ")
        verify_flac(staged[1], "STREAM TAGUÉ")
        verify_mp3(staged[2])
        fp = fingerprint(staged[0], mfth_id)
        report = {
            "version": "V8",
            "status": "SUCCESS",
            "id": mfth_id,
            "source": str(src),
            "source_sha256": file_hash(src),
            "title": title, "album": album,
            "artist": ARTIST, "cover": str(cover) if cover else None,
            "cover_embedded": bool(cover),
            "targets": {"master_lufs": MASTER_LUFS,
                        "stream_lufs": STREAM_LUFS, "true_peak_dbtp": TRUE_PEAK},
            "master": {"probe": probe(staged[0]), "normalization": a},
            "stream": {"probe": probe(staged[1]), "normalization": b},
            "mp3": {"probe": probe(staged[2])},
            "fingerprint": fp,
            "watermark": {"status": "NOT RUN",
                          "reason": "Commande audiowmark non intégrée sans validation de syntaxe."},
            "analysis_engines": {
                "essentia": "NOT RUN",
                "pedalboard": "NOT RUN",
                "matchering": "NOT RUN"
            },
            "created_utc": datetime.now(timezone.utc).isoformat()
        }
        # Préparer le rapport avant publication.
        report_tmp = work / "report.json"
        report_tmp.write_text(json.dumps(report, ensure_ascii=False, indent=2))
        pairs = list(zip(staged, destinations))
        report_dest = REPORTS / (name + ".json")
        fp_dest = FINGERPRINTS / (name + ".json")
        if report_dest.exists() or fp_dest.exists():
            raise RuntimeError("Rapport ou fingerprint déjà présent : arrêt sans écrasement.")
        fp_tmp = work / "fingerprint.json"
        fp_tmp.write_text(json.dumps(fp, ensure_ascii=False, indent=2))
        for source, dest in pairs:
            if dest.exists(): raise RuntimeError("Collision détectée : " + str(dest))
        # Publication : si une étape échoue, retirer uniquement les fichiers créés ici.
        try:
            for source, dest in pairs:
                os.replace(source, dest)
                committed.append(dest)
            os.replace(report_tmp, report_dest)
            committed.append(report_dest)
            if fp.get("available"):
                os.replace(fp_tmp, fp_dest)
                committed.append(fp_dest)
            add_registry(REGISTRY, [mfth_id, src, *destinations,
                                    datetime.now(timezone.utc).isoformat(), "SUCCESS"])
        except Exception:
            for p in reversed(committed):
                p.unlink(missing_ok=True)
            raise
        print("SUCCÈS : trois exports vérifiés.")
        print("Master :", destinations[0])
        print("Streaming :", destinations[1])
        print("MP3 :", destinations[2])
        print("Rapport :", report_dest)
    except Exception as exc:
        try:
            add_registry(FAILED, [mfth_id, src, str(exc),
                                  datetime.now(timezone.utc).isoformat(), "FAILED"])
        except Exception:
            pass
        raise
    finally:
        shutil.rmtree(work, ignore_errors=True)

def main():
    import argparse
    parser = argparse.ArgumentParser(description="MFTH Audio System V8")
    parser.add_argument("--check", action="store_true", help="Vérifier les dépendances et dossiers.")
    args = parser.parse_args()
    dirs()
    require_tools()
    if args.check:
        print("MFTH V8 : dépendances présentes.")
        print("Entrée Singles :", SINGLES)
        print("Entrée Albums :", ALBUMS)
        print("Sortie V8 :", V8)
        print("V6, V7 et leurs clés : non modifiés.")
        return 0
    files = []
    for folder in (SINGLES, ALBUMS):
        if folder.is_dir():
            files.extend(p for p in folder.rglob("*")
                         if p.is_file() and p.suffix.lower() in AUDIO)
    files = sorted(set(files), key=lambda p: (str(p.parent).lower(), p.name.lower()))
    if not files:
        print("Aucun audio trouvé dans les dossiers INBOX V3.")
        print("Singles :", SINGLES)
        print("Albums :", ALBUMS)
        return 0
    print("MFTH AUDIO SYSTEM V8")
    print("Pistes détectées :", len(files))
    print("Les originaux ne seront jamais modifiés.")
    print("Les anciennes versions et MFTH_SECRET.key ne sont pas utilisés en écriture.")
    errors = 0
    for i, src in enumerate(files, 1):
        print(f"\n{'=' * 48}\nPISTE {i}/{len(files)}")
        try:
            process(src, i)
        except Exception as exc:
            errors += 1
            print("ÉCHEC :", src.name)
            print(str(exc))
    print(f"\nTERMINÉ : {len(files)-errors} réussie(s), {errors} échec(s).")
    print("Registre V8 :", REGISTRY)
    print("Échecs V8 :", FAILED)
    return 1 if errors else 0

if __name__ == "__main__":
    sys.exit(main())
