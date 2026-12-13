"""Offline tests. Run from the repository root with python3 -m unittest discover -s tests."""
import csv
import json
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from city_film import STYLES, choose_provider, validate
from render import push_segments


def cli(*args, ok=True):
    result = sp.run([sys.executable, ROOT / "scripts/city_film.py", *args],
                    stdin=sp.DEVNULL, text=True, capture_output=True)
    if (result.returncode == 0) != ok:
        raise AssertionError(result.stdout + result.stderr)
    return result


class ProjectTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_menu_and_explicit_selection(self):
        with patch.object(sys.stdin, "isatty", return_value=True):
            for response, expected in [("", "none"), ("没有", "none"), ("Seedance", "seedance"),
                                       ("HappyWan", "happywan"), ("Google Flow", "flow")]:
                with patch("builtins.input", return_value=response) as prompt, patch("builtins.print"):
                    self.assertEqual(choose_provider(None), expected)
                    self.assertEqual(choose_provider("local"), "local")
                    prompt.assert_called_once()

    def test_all_presets_can_use_pictures_only(self):
        for key, style in STYLES.items():
            project = self.root / key
            cli("new", project, "--city", "测试", "--style", key)
            data = validate(project)
            self.assertEqual(data["provider"], "none")
            self.assertFalse((project/"videos").exists() or (project/"flow").exists())
            self.assertEqual(len(data["shots"]), len(style["roles"]))
            self.assertTrue(all(s["source"] == "still" and not {"step", "start", "hold", "hit"} & s.keys()
                                for s in data["shots"]))
            moves = push_segments(data)
            self.assertTrue(moves)
            if style["timeline"] == "town":
                self.assertNotIn(6, moves)
                self.assertEqual((moves[39], moves[1]), ((0, 108), (68, 108)))
        cli("new", self.root / "fixed", "--city", "测试", "--provider", "none", "--still-motion", "hold")
        self.assertFalse(push_segments(validate(self.root / "fixed")))

    def test_generic_video_plans(self):
        for service in ("seedance", "happywan", "flow", "other", "local"):
            project = self.root / service
            cli("new", project, "--style", "fenghua", "--city", "奉化", "--provider", service)
            data = validate(project)
            self.assertEqual(data["provider"], service)
            self.assertEqual({s["source"] for s in data["shots"]}, {"video", "still"})
            self.assertTrue((project/"videos").is_dir())
            self.assertFalse((project/"flow").exists())
            self.assertEqual(len({s["asset"] for s in data["shots"] if s["source"] == "video"}), 16)
            self.assertFalse(push_segments(data))

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Requires FFmpeg")
    def test_offline_exports_and_legacy_import(self):
        demo = self.root / "demo"
        shutil.copytree(ROOT / "assets/demo", demo)
        cli("render", demo, "--silent")
        out = demo / "release-silent"
        self.assertEqual(json.loads((out/"export.json").read_text())["push_shots"], [3])
        with (out/"timeline.csv").open(encoding="utf-8-sig") as f:
            self.assertEqual([r["静图运镜"] for r in csv.DictReader(f)], ["固定", "固定", "缓推"])
        raw = sp.check_output(["ffmpeg", "-v", "error", "-i", out/"clean.mp4", "-vf",
                               "scale=160:90,format=gray", "-f", "rawvideo", "-"])
        size = 160*90
        self.assertEqual(len(raw), 63*size)
        def distance(i, j):
            a, b = raw[i*size:(i+1)*size], raw[j*size:(j+1)*size]
            return sum(abs(x-y) for x, y in zip(a, b)) / size
        self.assertLess(distance(0, 5), 1.0)
        self.assertLess(distance(6, 10), 1.0)
        self.assertLess(distance(11, 35), distance(11, 62))
        self.assertGreater(distance(11, 62), 2.0)
        for src, folder in [("video", "videos"), ("flow", "flow")]:
            p = self.root / folder
            shutil.copytree(ROOT / "assets/demo", p)
            old = validate(p)
            del old["still_motion"]
            if src == "flow":
                del old["provider"]
            else:
                old["provider"] = "happywan"
            old["shots"][-1].update(source=src, start=1, step=1)
            (p/"plan.json").write_text(json.dumps(old), encoding="utf-8")
            cli("check", p, "--silent", ok=False)
            cli("render", p, "--silent", "--draft")
            self.assertEqual(json.loads((p/"draft-silent/export.json").read_text())["fallback"], [3])
            cli("ingest", p, "38", out/"clean.mp4")
            self.assertTrue((p/folder/"38.mp4").is_file())
            cli("check", p, "--silent")
            cli("render", p, "--silent", "--pack", "--out", p/"mixed")
            with zipfile.ZipFile(p/"mixed/edit.zip") as z:
                self.assertIn(folder + "/38.mp4", z.namelist())
            cli("render", p, "--silent", "--pack", "--stills-only")
            only = p/"release-silent"
            cli("verify", p, only)
            self.assertEqual(validate(p), old)
            with zipfile.ZipFile(only/"edit.zip") as z:
                self.assertFalse(any(n.startswith(("videos/", "flow/")) for n in z.namelist()))
                z.extractall(p/"restore")
            cli("check", p/"restore", "--silent")
            cli("verify", p/"restore", only)


if __name__ == "__main__":
    unittest.main()
