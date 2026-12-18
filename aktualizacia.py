"""Admin update of the local systemd installation, pinned to a successful upstream build."""
import contextlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request

import common
import stats
import verzia

ROOT = Path(common.ROOT)
REPO = "soso8782/samsung_heat_pump-ai-control"
API = "https://api.github.com/repos/" + REPO
RAW = "https://raw.githubusercontent.com/" + REPO
REMOTE = "https://github.com/" + REPO + ".git"
UNIT = "kurenie-update"
SHA = re.compile("[0-9a-f]{40}")
LOCK = threading.Lock()
ACTIVE = {"queued", "checking", "backup", "installing"}


class Refused(Exception):
    pass


def get(url, size=1048576):
    req = urllib.request.Request(url, headers={"User-Agent": verzia.USER_AGENT})
    with urllib.request.urlopen(req, timeout=8) as resp:
        body = resp.read(size + 1)
    if len(body) > size:
        raise Refused("failed")
    return body.decode("utf-8")


def candidate():
    """Only push runs from this repo and workflow. Never execute a client-supplied ref."""
    runs = json.loads(get(API + "/actions/workflows/testy.yml/runs?branch=main&event=push&per_page=1"))
    run = (runs.get("workflow_runs") or [{}])[0]
    sha = run.get("head_sha")
    if (run.get("event") != "push" or run.get("head_branch") != "main" or run.get("status") != "completed"
            or run.get("conclusion") != "success" or (run.get("head_repository") or {}).get("full_name") != REPO
            or not isinstance(sha, str) or not SHA.fullmatch(sha)):
        raise Refused("no_ci")
    version = get(RAW + "/" + sha + "/VERSION", 64).strip()
    if not verzia.parse_semver(version):
        raise Refused("no_ci")
    return sha, version


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, check=True, text=True,
                          timeout=90, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}).stdout.strip()


def validate(cfg, sha=None):
    if not verzia.update_check_on(cfg) or common.is_dry(cfg) or cfg.get("WEB_UPDATE", "1") != "1":
        raise Refused("disabled")
    if os.geteuid() != 0 or not shutil.which("systemd-run") or not (ROOT / ".git").is_dir():
        raise Refused("unsupported")
    if git("status", "--porcelain", "--untracked-files=no"):
        raise Refused("dirty")
    remote = git("remote", "get-url", "origin").removesuffix(".git")
    if remote not in (REMOTE[:-4], "git@github.com:" + REPO, "ssh://git@github.com/" + REPO):
        raise Refused("origin")
    checked, version = candidate()
    if sha is not None and sha != checked:
        raise Refused("changed")
    current = verzia.parse_semver(verzia.app_version())
    if not current:
        raise Refused("unsupported")
    if verzia.parse_semver(version) <= current:
        raise Refused("current")
    return checked, version


def preview(cfg):
    try:
        sha, version = validate(cfg)
        # Treat the changelog as plain text in the browser.
        changelog = get(RAW + "/" + sha + "/CHANGELOG.md")
        notes = []
        for part in re.split(r"(?m)^## (?=\[)", changelog)[1:]:
            release = verzia.parse_semver(part.split("]", 1)[0].lstrip("["))
            if release and verzia.parse_semver(verzia.app_version()) < release <= verzia.parse_semver(version):
                notes.append(part.strip())
        return {"stage": "ready", "sha": sha, "version": version, "notes": "\n\n".join(notes)[:5000]}
    except Refused as e:
        return {"stage": str(e)}
    except Exception:
        return {"stage": "failed"}


def backup(cfg, directory):
    """Make private SQLite snapshots including WAL data. A partial set is never published."""
    directory.mkdir(parents=True, mode=0o700, exist_ok=True)
    if directory.is_symlink():
        raise Refused("backup_error")
    stamp = time.strftime("before-%Y%m%d-%H%M%S")
    with tempfile.TemporaryDirectory(dir=directory) as tmp:
        dst = Path(tmp)
        for name, path in (("tc.db", cfg["TC_DB"]), ("agent.db", cfg["AGENT_DB"]), ("stats.db", stats._db_path(cfg))):
            if not Path(path).exists():
                continue
            with contextlib.closing(stats._ro(path)) as src, contextlib.closing(sqlite3.connect(dst / name)) as target:
                src.backup(target, pages=512)
                if target.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                    raise Refused("backup_error")
        for name in ("config.env", "profil.json", "vapid.json", "cf_token", "cf_api", "ims_hourly.json"):
            src = ROOT / name
            if src.is_file():
                shutil.copyfile(src, dst / name)
        (dst / "revision").write_text(git("rev-parse", "HEAD") + "\n")
        dst.rename(directory / stamp)
    for older in sorted(directory.glob("before-????????-??????"))[:-3]:
        if older.is_dir() and not older.is_symlink() and (older / "revision").is_file():
            shutil.rmtree(older)
    return stamp


def record(stage, **data):
    folder = ROOT / "backup"
    folder.mkdir(mode=0o700, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=folder, delete=False) as out:
        json.dump({"stage": stage, "ts": int(time.time()), **data}, out)
    os.replace(out.name, folder / "update.json")


def status():
    try:
        data = json.loads((ROOT / "backup/update.json").read_text())
    except (OSError, ValueError):
        return {"stage": "idle"}
    if data["stage"] in ACTIVE and time.time() - data["ts"] > 1200:
        data["stage"] = "interrupted"
    return data


def launch(cfg, body):
    if set(body) != {"sha"} or not isinstance(body["sha"], str) or not SHA.fullmatch(body["sha"]):
        return 400, {"stage": "changed"}
    if not LOCK.acquire(False):
        return 409, {"stage": "busy"}
    try:
        if status()["stage"] in ACTIVE:
            return 409, {"stage": "busy"}
        sha, version = validate(cfg, body["sha"])
        record("queued", version=version)
        try:
            subprocess.run(["systemd-run", "--quiet", "--collect", "--unit=" + UNIT,
                            "--working-directory=" + str(ROOT), "--property=UMask=0077",
                            sys.executable, str(ROOT / "aktualizacia.py"), sha],
                           timeout=15, check=True, capture_output=True)
        except (OSError, subprocess.SubprocessError):
            record("failed")
            return 503, {"stage": "failed"}
        return 202, {"stage": "queued", "version": version}
    except Refused as e:
        return 409, {"stage": str(e)}
    except Exception:
        return 503, {"stage": "failed"}
    finally:
        LOCK.release()


def worker(sha):
    """Runs in a separate unit that survives restarting kurenie-web."""
    import fcntl
    os.umask(0o077)
    cfg = common.load_cfg()
    details = {}
    try:
        with (ROOT / ".git/kurenie-update.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            record("checking")
            checked, version = validate(cfg, sha)
            details = {"version": version, "sha": checked}
            old = git("rev-parse", "HEAD")
            git("fetch", "--quiet", "--no-tags", REMOTE, "refs/heads/main")
            if git("rev-parse", "FETCH_HEAD") != checked or git("show", checked + ":VERSION") != version:
                raise Refused("changed")
            git("merge-base", "--is-ancestor", old, checked)
            record("backup", **details)
            try:
                details["backup"] = backup(cfg, ROOT / "backup/updates")
            except Exception:
                raise Refused("backup_error") from None
            if git("rev-parse", "HEAD") != old:
                raise Refused("changed")
            record("installing", **details)
            result = subprocess.run(["/bin/bash", str(ROOT / "update.sh"), "--ref", checked, str(ROOT)],
                                    cwd=ROOT, env={**os.environ, "KURENIE_PINNED": checked,
                                                   "KURENIE_LOCK_FD": str(lock.fileno())},
                                    pass_fds=(lock.fileno(),))
            head = git("rev-parse", "HEAD")
            if result.returncode or head != checked:
                raise Refused("previous" if head == old else "failed")
            record("done", **details)
            return 0
    except Refused as e:
        record(str(e), **details)
    except Exception:
        record("failed", **details)
    return 1


if __name__ == "__main__":
    sys.exit(worker(sys.argv[1]) if len(sys.argv) == 2 and SHA.fullmatch(sys.argv[1]) else 2)
