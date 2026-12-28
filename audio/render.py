#!/usr/bin/env python3
"""Narrate articles: spoken scripts in audio/scripts/ (written by audio/script.mjs) -> MP3s in the private R2 bucket substrate-audio.

    cd audio && poetry run python render.py k8s/essentials/pods      # render, encode, upload one script
    audio/render_all.sh [N]                                      # every script whose text changed (or the next N), one at a time
    cd audio && poetry run python render.py --no-upload KEY ...  # render only (background jobs have no network)
    cd audio && poetry run python render.py --upload-only KEY ...  # then upload what was rendered
    python3 audio/render.py --check                              # stdlib only: fail if any MP3 is stale
    python3 audio/render.py --accept KEY ...                     # the article changed, but not what's spoken

A script is plain text, one spoken paragraph per block. Lines starting with '#' are spoken
headings, with a longer pause around them; '[pause N]' is N seconds of silence. Front matter
gives the title and the article it was written from.

The voice is Kokoro (kokoro-onnx, on the CPU), British male "bm_george" (Brad's pick, 2026-12-23).
Model files live in ~/.cache/substrate-audio. Output: 64 kbps mono MP3, about 0.5 MB a minute.

src/data/audio.json is the manifest the site reads: for each article path, the script's hash,
the hash of the article it was narrated from ("source"), the voice, the duration and the size.
When an article changes, node audio/script.mjs --write rewrites its script; if what's spoken changed,
--check fails until it's rendered again (--all does every one that needs it). A script kept by hand
(`hand: true`) isn't rewritten: --check then fails when its article moves on, until you update and
render it, or --accept it because nothing spoken changed. The build can't render, so
components/Listen.astro tells listeners when a narration predates the article's latest edit.

Uploads read ~/.config/substrate-audio/r2.env (R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY,
a token limited to the substrate-audio bucket) and hand them to rclone through its environment; they
are never printed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import cache
from multiprocessing import Value
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SCRIPTS = HERE / "scripts"
OUT = HERE / "out"                      # local MP3s, gitignored
MANIFEST = ROOT / "src" / "data" / "audio.json"
MODEL = Path.home() / ".cache" / "flux-audio"  # the same voice model as Flux & Filament
CREDS = Path.home() / ".config" / "substrate-audio" / "r2.env"
BUCKET = "substrate-audio"
CORES = 3                               # per render job

VOICE, LANG, SPEED = "bm_george", "en-gb", 1.0
GAP, HEADING_GAP = 0.55, 1.1           # seconds of silence after a paragraph, and around a heading

# Words Kokoro's dictionary reads wrongly, and the spelling that makes it say them right.
# Scripts keep the real word; this is applied at render time. The hash covers the text as
# spoken, so a new entry marks only the scripts that contain the word as stale.
# Test a word first: Kokoro(...).tokenizer.phonemize("word", "en-gb").
SAY_AS = {
    "kubectl": "kube C T L", "systemctl": "system C T L", "journalctl": "journal C T L", "crictl": "cry C T L",
    "systemd": "system dee", "etcd": "et-see-dee", "containerd": "container dee", "forevd": "for-ev-dee", "runc": "run C",
    "kubeconfig": "kube-config", "kubelogin": "kube login", "podinfo": "pod info", "traefik": "traffic", "gcloud": "gee-cloud",
    "regex": "rej-ex", "regexes": "rej-exes", "regexp": "rej-ex", "yq": "Y Q", "xargs": "X args", "uniq": "unique", "ufw": "U F W",
    "stdin": "standard in", "stdout": "standard out", "stderr": "standard error",
    "passwd": "password", "mkdir": "make dir", "chgrp": "change group", "nologin": "no login", "useradd": "user add",
    "userdel": "user del", "updatedb": "update D B", "seccomp": "sec comp", "javac": "java C", "enum": "ee-num", "enums": "ee-nums",
    "gitignore": "git ignore", "dockerignore": "docker ignore", "dotenv": "dot env", "ingressclass": "ingress class", "appuser": "app user",
    "idempotent": "eye-dem-potent", "idempotency": "eye-dem-potency", "idempotence": "eye-dem-potence", "memoization": "memo-ization", "memoized": "memo-ized",
    "k8s": "kubernetes", "k0s": "K zero S", "spiffe": "spiffy", "etc": "et-see", "ed25519": "E D two five five one nine", "x25519": "X two five five one nine",
    "ipv4": "I P V four", "ipv6": "I P V six", "kubelet": "koob-lit", "redis": "red-iss", "sudo": "soo-doo",
    "sha256": "shah two five six", "goarch": "go arch", "nonce": "nonss", "0x7ffebc963d54": "zero X seven F F E, ending in D five four", "sigint": "sig int", "sighup": "sig hup",
}
# Words no spelling fixes: the sounds the dictionary gives, and the right ones. "Linux" came out as
# "lin-UHKS", its second half as strong as its first (Brad, 2026-12-27).
SOUNDS = {"linux": ("lˈɪnʌks", "lˈɪnɪks"), "async": ("ɐsˈɪŋk", "ˈeɪsɪŋk")}
SAY_RE = re.compile(r"\b(" + "|".join(map(re.escape, SAY_AS)) + r")\b", re.IGNORECASE)


def say_as(text: str) -> str:
    def swap(m: re.Match) -> str:
        out = SAY_AS[m.group(0).lower()]
        return out[0].upper() + out[1:] if m.group(0)[0].isupper() else out
    return ACRONYM_RE.sub(lambda m: ACRONYMS[m.group(0)], SAY_RE.sub(swap, text))


# Acronyms Kokoro reads as words, or whose A it reads as the article "a" ("eh" makes it say the letter).
# Case-sensitive. A plural is spelled out with a z sound on its last letter, which it otherwise drops.
SPELL = ("AWS AST CI CLI OCI CRI CA CAA UID GID OIDC AKS EKS ISA SAN IAM BRE ERE PCRE ECR IPC IDE OCSP SOA EEVDF EBNF AXFR ASN AD "
         "SPF RHCSA ECMP CNI CSI MITM").split()
PLURAL = "TPM HSM PCR VM ID PR CRD SRE CLI TTL CA NFA DFA FSM UID AST IDE PID CTE BSD ISA PDA".split()
NAME = {"A": "eh", "H": "aitch", "W": "double-you"}
LAST = {"A": "eh's", "D": "dees", "E": "ease", "I": "eyes", "L": "ells", "M": "ems", "R": "ars", "S": "esses", "T": "tees"}
ACRONYMS = {w: " ".join(NAME.get(c, c) for c in w) for w in SPELL}
ACRONYMS |= {f"{w}s": " ".join([*(NAME.get(c, c) for c in w[:-1]), LAST[w[-1]]]) for w in PLURAL}
ACRONYMS |= {"PIDs": "pids", "SNAT": "S nat", "WSL2": "W S L two"}
ACRONYM_RE = re.compile(r"\b(" + "|".join(ACRONYMS) + r")\b")


def parse(text: str) -> tuple[dict, list[tuple[str, object]]]:
    """Front matter, then ('say', text) / ('heading', text) / ('pause', seconds) items."""
    meta = {}
    if text.startswith("---\n"):
        head, text = text[4:].split("\n---\n", 1)
        for line in head.splitlines():
            k, _, v = line.partition(":")
            v = v.strip()
            meta[k.strip()] = json.loads(v) if v.startswith('"') else v
    items = []
    for block in re.split(r"\n\s*\n", text.strip()):
        block = " ".join(block.split())
        if m := re.fullmatch(r"\[pause (\d+(?:\.\d+)?)\]", block):
            items.append(("pause", float(m.group(1))))
        elif block.startswith("#"):
            items.append(("heading", say_as(block.lstrip("#").strip())))
        elif block:
            items.append(("say", say_as(block)))
    return meta, items


def digest(text: str) -> str:
    """Hash of what is spoken (after SAY_AS) and how: voice, language, speed, and the title in the MP3's tags."""
    meta, items = parse(text)
    spoken = json.dumps([meta.get("title", ""), items], ensure_ascii=False)
    sounds = "".join(right for word, (_, right) in SOUNDS.items() if word in spoken.lower())
    return hashlib.sha256(f"{VOICE}|{LANG}|{SPEED}|{spoken}{sounds}".encode()).hexdigest()[:16]


def article_hash(key: str) -> str:
    """Hash of an article's body (front matter left out), as Listen.astro computes it at build time."""
    text = (ROOT / "src" / "content" / f"{key}.md").read_text()
    if text.startswith("---\n"):
        text = text[4:].split("\n---\n", 1)[1]
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def by_hand(script: Path) -> bool:
    return parse(script.read_text())[0].get("hand") == "true"


def load_manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}


def key_of(script: Path) -> str:
    """k8s/essentials/pods (the R2 key without .mp3, and the article's path without slashes)."""
    return script.relative_to(SCRIPTS).with_suffix("").as_posix()


def pin(counter, jobs: int) -> None:
    """Give each worker its own few cores at the lowest priority: this may be a machine with other work to do."""
    with counter.get_lock():
        n = counter.value
        counter.value += 1
    cores = sorted(os.sched_getaffinity(0))
    os.sched_setaffinity(0, cores[n * CORES:(n + 1) * CORES] or cores[:CORES])
    os.nice(19)


@cache
def narrator():
    """The voice, kept to CORES threads: left alone, onnxruntime starts one on every core whatever pin() says."""
    import onnxruntime as rt  # noqa: PLC0415 - only the render path needs the heavy imports
    from kokoro_onnx import Kokoro  # noqa: PLC0415
    opts = rt.SessionOptions()
    opts.intra_op_num_threads = CORES
    opts.enable_cpu_mem_arena = False  # its pool grows with every new sentence length and never shrinks:
    opts.enable_mem_pattern = False    # one worker reached 13 GB and took server1 down (2026-12-26)
    session = rt.InferenceSession(str(MODEL / "kokoro-v1.0.onnx"), opts, providers=["CPUExecutionProvider"])
    return Kokoro.from_session(session, str(MODEL / "voices-v1.0.bin"))


def sounds(text: str) -> str:
    """The text as phonemes, with SOUNDS put right."""
    said = narrator().tokenizer.phonemize(text, LANG)
    for wrong, right in SOUNDS.values():
        said = said.replace(wrong, right)
    return said


def render(script: Path) -> dict:
    import numpy as np  # noqa: PLC0415 - only the render path needs the heavy imports
    import soundfile as sf  # noqa: PLC0415

    text = script.read_text()
    meta, items = parse(text)
    kokoro = narrator()
    rate = 24000
    silence = lambda s: np.zeros(int(rate * s), dtype=np.float32)  # noqa: E731
    parts = [silence(0.4)]
    for i, (kind, value) in enumerate(items):
        if kind == "pause":
            parts.append(silence(value))
            continue
        samples, rate = kokoro.create(sounds(value), voice=VOICE, speed=SPEED, lang=LANG, is_phonemes=True)
        if kind == "heading":
            parts += [silence(HEADING_GAP - GAP), samples.astype(np.float32), silence(HEADING_GAP)]
        else:
            parts += [samples.astype(np.float32), silence(GAP)]
    audio = np.concatenate(parts)
    OUT.mkdir(exist_ok=True)
    mp3 = OUT / f"{key_of(script).replace('/', '__')}.mp3"
    with tempfile.NamedTemporaryFile(suffix=".wav") as wav:
        sf.write(wav.name, audio, rate)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", wav.name, "-ac", "1", "-b:a", "64k",
                        "-metadata", f"title={meta.get('title', key_of(script))}",
                        "-metadata", "artist=Substrate", "-metadata", "album=Substrate",
                        str(mp3)], check=True)
    seconds = round(len(audio) / rate)
    print(f"  {time.strftime('%H:%M')} {key_of(script)}: {seconds // 60}:{seconds % 60:02d}, {mp3.stat().st_size / 1e6:.1f} MB")
    return {"hash": digest(text), "source": article_hash(key_of(script)), "voice": VOICE, "seconds": seconds, "bytes": mp3.stat().st_size,
            "title": meta.get("title", ""), "file": mp3}


def upload(mp3: Path, key: str) -> None:
    env = dict(os.environ)
    for line in CREDS.read_text().splitlines():
        k, _, v = line.partition("=")
        if k.strip():
            env[k.strip()] = v.strip()
    env.update({
        "RCLONE_CONFIG_R2_TYPE": "s3", "RCLONE_CONFIG_R2_PROVIDER": "Cloudflare",
        "RCLONE_CONFIG_R2_ACCESS_KEY_ID": env["R2_ACCESS_KEY_ID"],
        "RCLONE_CONFIG_R2_SECRET_ACCESS_KEY": env["R2_SECRET_ACCESS_KEY"],
        "RCLONE_CONFIG_R2_ENDPOINT": f"https://{env['R2_ACCOUNT_ID']}.r2.cloudflarestorage.com",
        "RCLONE_CONFIG_R2_NO_CHECK_BUCKET": "true",
    })
    r = subprocess.run(["rclone", "copyto", "--header-upload", "Content-Type: audio/mpeg", str(mp3),
                        f"r2:{BUCKET}/{key}.mp3"], env=env, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"upload failed for {key} (rclone exit {r.returncode}); output withheld, it may hold the endpoint")
    print(f"  uploaded {key}.mp3")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("keys", nargs="*", help="scripts to render, as section/slug")
    ap.add_argument("--all", action="store_true", help="render every script whose text changed")
    ap.add_argument("--check", action="store_true", help="fail if any script differs from its rendered MP3; render nothing")
    ap.add_argument("--accept", action="store_true",
                    help="record the articles as narrated as they stand (an edit that changes nothing spoken)")
    ap.add_argument("--jobs", type=int, default=1, help="articles to render at once, on three cores each")
    ap.add_argument("--no-upload", action="store_true", help="render locally only")
    ap.add_argument("--upload-only", action="store_true",
                    help="upload already-rendered MP3s from audio/out/ (after a --no-upload render, e.g. in the background)")
    args = ap.parse_args()

    manifest = load_manifest()
    scripts = sorted(SCRIPTS.rglob("*.md"))
    if args.check:
        stale = [key_of(s) for s in scripts if manifest.get(f"/{key_of(s)}/", {}).get("hash") != digest(s.read_text())]
        orphans = [k for k in manifest if not (SCRIPTS / f"{k.strip('/')}.md").exists()]
        for k in stale:
            print(f"audio: stale or never rendered: {k} (cd audio && poetry run python render.py {k})")
        for k in orphans:
            print(f"audio: in the manifest with no script: {k}")
        moved = [key_of(s) for s in scripts if key_of(s) not in stale and by_hand(s)
                 and manifest[f"/{key_of(s)}/"].get("source") != article_hash(key_of(s))]
        for k in moved:
            print(f"audio: the article changed since it was narrated: {k} (update audio/scripts/{k}.md and render it, "
                  f"or if nothing spoken changed: python3 audio/render.py --accept {k})")
        if not stale and not orphans and not moved:
            print(f"audio: in step ({len(scripts)} scripts)")
        return 1 if stale or orphans or moved else 0

    if args.accept:
        for k in args.keys:
            entry = manifest.get(f"/{k}/")
            if not entry or entry.get("hash") != digest((SCRIPTS / f"{k}.md").read_text()):
                sys.exit(f"{k}: its script isn't rendered as it stands; render it instead of accepting")
            entry["source"] = article_hash(k)
            print(f"  accepted {k}: narration stands for the article as it is now")
        MANIFEST.write_text(json.dumps(dict(sorted(manifest.items())), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return 0

    if args.upload_only:
        for k in args.keys:
            if manifest.get(f"/{k}/", {}).get("hash") != digest((SCRIPTS / f"{k}.md").read_text()):
                sys.exit(f"{k}: the rendered MP3 doesn't match its script; render it first")
            upload(OUT / f"{k.replace('/', '__')}.mp3", k)
        return 0

    todo = [SCRIPTS / f"{k}.md" for k in args.keys]
    if args.all:
        todo = [s for s in scripts if manifest.get(f"/{key_of(s)}/", {}).get("hash") != digest(s.read_text())]
    if missing := [s for s in todo if not s.exists()]:
        sys.exit(f"no script: {missing[0]}")

    def save() -> None:
        MANIFEST.write_text(json.dumps(dict(sorted(manifest.items())), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    for s in scripts:  # an edit that changed nothing spoken: the narration still stands
        entry = manifest.get(f"/{key_of(s)}/")
        if entry and s not in todo and not by_hand(s):
            entry["source"] = article_hash(key_of(s))
    save()
    with ProcessPoolExecutor(args.jobs, initializer=pin, initargs=(Value("i", 0), args.jobs)) as pool:
        jobs = {pool.submit(render, s): s for s in todo}
        for job in as_completed(jobs):
            s, info = jobs[job], job.result()
            if not args.no_upload:
                upload(info["file"], key_of(s))
            info.pop("file")
            manifest[f"/{key_of(s)}/"] = info
            save()
    return 0


if __name__ == "__main__":
    sys.exit(main())
