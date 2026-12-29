"""Run from any location with python3 -B tools/test_api.py. Offline tests only."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import shutil
import subprocess
import sys
import unittest

from prepare_api import DATASETS, EXAMPLE_TIME, demo_files, expected, project, no_duplicates
ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "tools/prepare_api.py"

class StaticAPITests(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.path = Path(work.name)
        self.raw = self.path / "simulated"
        self.raw.mkdir()

    def pack(self, *options, ok=True):
        output = self.path/"candidate"
        r=subprocess.run([sys.executable,"-B",str(PACK),*options,str(output)],capture_output=True)
        self.assertEqual(r.returncode==0,ok,r.stderr)
        return output

    def test_examples(self):
        folder=self.pack("--preview")/"v1"
        self.assertEqual(len(list(folder.glob("*.json"))),6)
        for f in folder.iterdir():
            self.assertEqual(f.read_bytes(),(ROOT/"api/preview/v1"/f.name).read_bytes())
            self.assertEqual(f.read_bytes(),(ROOT/"docs/public/examples/v1"/f.name).read_bytes())
        self.assertTrue(json.loads((folder/"index.json").read_bytes())["preview"])
        self.pack("--preview",ok=False)

    def test_discovery(self):
        output=project(demo_files(),True)
        spec=output["openapi.json"]
        index=output["index.json"]
        self.assertEqual({e["path"] for e in index["endpoints"]}|{"/v1/"},set(spec["paths"]))
        for e in index["endpoints"]:
            self.assertIn(e["path"].split("/")[-1],output)
            path=e["docs"].split("moosematrix.com/")[1]
            self.assertTrue((ROOT/"docs/public"/path/"index.html").exists())
        def walk(node):
            if isinstance(node,dict):
                if "$ref" in node:
                    self.assertIn(node["$ref"].split("/")[-1],spec["components"]["schemas"])
                for child in node.values(): walk(child)
            elif isinstance(node,list):
                for child in node: walk(child)
        walk(spec)
        self.assertEqual(len(spec["paths"]),6)
        self.assertTrue(all(set(item)=={"get"} for item in spec["paths"].values()))

    def test_optional_feed(self):
        files=demo_files()
        del files["hn_topics"]
        for key,obj in files.items():
            (self.raw/(key+".json")).write_text(json.dumps(obj))
        (self.raw/"unpublished.json").write_text("{}")
        (self.raw/"unrelated.txt").write_text("not a snapshot")
        root=self.pack("--validated",str(self.raw))
        self.assertEqual(sorted(f.name for f in (root/"v1").iterdir()),
                         ["advisories.json","attribution.json","economy.json","index.json","openapi.json"])
        for f in ("index.json","openapi.json"):
            self.assertNotIn("hn_topics",(root/"v1"/f).read_text())
        self.build_release(root,False)

    def build_release(self,root,has_hn):
        # Test the release switch in a scratch copy, retaining the preview artifact.
        site=self.path/"site"
        shutil.copytree(ROOT/"docs/src",site/"docs/src")
        shutil.copytree(ROOT/"api/preview",site/"api/preview")
        shutil.copy2(ROOT/"docs/build.sh",site/"docs/build.sh")
        build=["sh",str(site/"docs/build.sh"),"release"]
        bad=subprocess.run([*build,str(site/"api/preview")],capture_output=True)
        self.assertNotEqual(bad.returncode,0)
        subprocess.run([*build,str(root)],check=True)
        html=(site/"docs/public/api/index.html").read_text()
        self.assertIn('href="https://api.moosematrix.com/v1/"',html)
        self.assertNotIn("View sample",html)
        self.assertNotIn("noindex",html)
        self.assertEqual("Unavailable" in html,not has_hn)
        for p in (site/"docs/public").rglob("*.html"):
            page=p.read_text()
            self.assertNotIn("{{",page)
            self.assertNotIn('href="/examples/',page)
            self.assertNotIn("API preview",page)
            if not has_hn: self.assertNotIn('href="https://api.moosematrix.com/v1/hn_topics.json"',page)

    def test_full_release(self):
        for key,obj in demo_files().items():
            (self.raw/(key+".json")).write_text(json.dumps(obj))
        root=self.pack("--validated",str(self.raw))
        self.build_release(root,True)

    def test_bad_inputs(self):
        for key in ("advisories","economy","attribution"):
            files=demo_files()
            files[key]["unpublished"]="extra"
            with self.assertRaises(ValueError): project(files,False)
        files=demo_files()
        files["hn_topics"]["discussions"]=[{"id":41,"title":"unpublished"}]
        with self.assertRaises(ValueError): project(files,False)
        files=demo_files()
        files["economy"]["series"]=[{"source":"bls"}]
        with self.assertRaises(ValueError): project(files,False)
        files=demo_files()
        files["economy"]["notices"]=[]
        with self.assertRaises(ValueError): project(files,False)
        self.assertFalse(self.pack("--validated",str(self.raw),ok=False).exists())
        self.assertFalse(self.pack("--validated",str(ROOT/"api/preview/v1"),ok=False).exists())
        with self.assertRaises(ValueError): json.loads('{"a":0,"a":0}',object_pairs_hook=no_duplicates)

    def test_clock(self):
        self.assertEqual(expected(EXAMPLE_TIME,"hourly"),"2026-12-01T13:00:00Z")
        self.assertEqual(expected(EXAMPLE_TIME,"weekly"),"2026-12-08T12:00:00Z")
        self.assertEqual(expected(EXAMPLE_TIME,"monthly"),"2027-01-01T12:00:00Z")
        self.assertEqual(expected("2028-01-31T00:00:00Z","monthly"),"2028-02-29T00:00:00Z")
        self.assertIsNone(expected(EXAMPLE_TIME,"on_change"))

if __name__ == "__main__":
    unittest.main()
