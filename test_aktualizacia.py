"""Offline update checks. Only disposable git repositories and dummy services."""
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import tempfile
import unittest
from contextlib import closing
from unittest.mock import patch

import aktualizacia as up

SHA = "a" * 40


class Update(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root/".git").mkdir()
        root = patch.object(up, "ROOT", self.root)
        root.start()
        self.addCleanup(root.stop)
        self.run_meta = dict(event="push", head_branch="main", status="completed", conclusion="success",
                             head_repository={"full_name": up.REPO}, head_sha=SHA)

    def test_pinned_ci(self):
        with patch.object(up, "get", side_effect=[json.dumps({"workflow_runs":[self.run_meta]}), "3.1.0\n"]):
            self.assertEqual(up.candidate(),(SHA, "3.1.0"))
        for bad in (dict(event="pull_request"), dict(head_branch="dev"), dict(conclusion="failure"),
                    dict(head_sha="main"), dict(head_repository={"full_name":"another/fork"})):
            with self.subTest(bad=bad), patch.object(up,"get",return_value=json.dumps({"workflow_runs":[dict(self.run_meta, **bad)]})):
                with self.assertRaises(up.Refused):
                    up.candidate()

    def test_disabled_and_bad_input(self):
        with patch.object(up,"candidate") as check:
            self.assertEqual(up.preview({"DRY_RUN":"1"})["stage"],"disabled")
            self.assertEqual(up.preview({"WEB_UPDATE":"0"})["stage"],"disabled")
            for body in ({"sha":"main"},{"sha":";"},{"sha":SHA,"ref":"origin/main"},{"sha":False},{}):
                self.assertEqual(up.launch({},body)[0],400)
            check.assert_not_called()

    def test_changed_branch_or_modified_files_block_install(self):
        with patch.object(up.os,"geteuid",return_value=0), patch.object(up.shutil,"which",return_value="systemd-run"), \
                patch.object(up, "candidate",return_value=(SHA,"999.0.0")), patch.object(up,"git",side_effect=["",up.REMOTE," M a.py"]):
            self.assertEqual(up.launch({},{"sha":"b"*40})[1]["stage"],"changed")
            self.assertEqual(up.preview({})["stage"],"dirty")

    def test_job_status_and_launch(self):
        with patch.object(up, "validate",return_value=(SHA,"3.1.0")), patch.object(up.subprocess,"run") as call:
            self.assertEqual(up.launch({},{"sha":SHA})[0],202)
            self.assertEqual(call.call_args[0][0][-1],SHA)
            self.assertEqual(up.status()["stage"],"queued")
            self.assertEqual(up.launch({},{"sha":SHA})[0],409)
            self.assertEqual(call.call_count,1)
        with patch.object(up.time,"time",return_value=up.status()["ts"]+1201):
            self.assertEqual(up.status()["stage"],"interrupted")

    def test_wal_backup(self):
        cfg = {"TC_DB":str(self.root/"source.db"),"STATS_DB":str(self.root/"stats.db"),"AGENT_DB":str(self.root/"agent.db")}
        (self.root/"profil.json").write_text("{}")
        (self.root/"config.env").write_text("DRY_RUN=1")
        with closing(sqlite3.connect(cfg["TC_DB"])) as db, patch.object(up, "git",return_value=SHA):
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("CREATE TABLE sample(val INTEGER)")
            db.execute("INSERT INTO sample VALUES(42)")
            db.commit()
            dst = self.root/"backup"
            saved = dst/up.backup(cfg,dst)
            with closing(sqlite3.connect(saved/"tc.db")) as copy:
                self.assertEqual(copy.execute("SELECT * FROM sample").fetchone()[0],42)
            self.assertEqual((saved/"config.env").read_text(),"DRY_RUN=1")
            self.assertEqual((saved/"profil.json").read_text(),"{}")
            self.assertFalse(saved.stat().st_mode & 0o077)

    def test_backup_failure_prevents_launch(self):
        with patch.object(up, "validate",return_value=(SHA,"3.1.0")), patch.object(up, "git",side_effect=["b"*40,None,SHA,"3.1.0",None]), \
                patch.object(up,"backup",side_effect=OSError()), patch.object(up.subprocess,"run") as cmd, patch.object(up.os,"umask"):
            self.assertEqual(up.worker(SHA),1)
            cmd.assert_not_called()
            self.assertEqual(up.status()["stage"],"backup_error")


@unittest.skipUnless(shutil.which("git") and shutil.which("flock"), "git and flock required")
class Script(unittest.TestCase):
    def run_update(self, broken):
        def git(*args):
            return subprocess.check_output(["git",*args],cwd=d,text=True,stderr=subprocess.STDOUT).strip()

        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            git("init","-q")
            git("config","user.name","Test")
            git("config","user.email","test@example.invalid")
            git("config","commit.gpgsign","false")
            shutil.copyfile(Path(__file__).with_name("update.sh"),d/"update.sh")
            (d/"VERSION").write_text("1.0.0\n")
            (d/"common.py").write_text("def load_cfg(): return {'WEB_PORT':1}\n")
            git("add","VERSION","common.py","update.sh")
            git("commit","-qm","original")
            original = git("rev-parse","HEAD")
            (d/"VERSION").write_text("2.0.0\n")
            if broken == "syntax":
                (d/"common.py").write_text("def broken(\n")
            git("commit","-qam","upgrade")
            new = git("rev-parse","HEAD")
            git("checkout","-q","--detach",original)
            (d/"profil.json").write_text("{}")
            tools = d/"bin"
            tools.mkdir()
            for name, result in {"id":"echo 0","systemctl":"exit 0","sleep":"exit 0",
                                 "python3":'if [ "$1" = "-c" ]; then exit %d; fi\nexec "%s" "$@"' %
                                           (1 if broken=="http" else 0,os.sys.executable)}.items():
                executable=tools/name
                executable.write_text("#!/bin/sh\n"+result+"\n")
                executable.chmod(0o700)
            env=dict(os.environ,PATH=str(tools)+os.pathsep+os.environ["PATH"],KURENIE_PINNED=new)
            r=subprocess.run(["bash","update.sh","--ref",new,str(d)],cwd=d,env=env,capture_output=True,timeout=25)
            self.assertEqual(git("rev-parse","HEAD"),original if broken else new,r.stderr)
            self.assertEqual(r.returncode,1 if broken else 0,r.stderr)
            self.assertEqual((d/"profil.json").read_text(),"{}")

    def test_rollback_bad_syntax(self):
        self.run_update("syntax")

    def test_rollback_bad_http(self):
        self.run_update("http")

    def test_upgrade(self):
        self.run_update(None)


if __name__ == "__main__":
    unittest.main()
