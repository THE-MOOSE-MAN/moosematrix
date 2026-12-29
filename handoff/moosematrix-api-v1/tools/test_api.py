"""Offline regression tests. No requests, real credentials, or live files."""
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from prepare_api import examples, NOTICES

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "docs/public"
PACK = ROOT / "tools/prepare_api.py"
FILES = {"index","economy","advisories","hn_topics","attribution","status","changelog","releases","openapi"}

class StaticAPITests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)

    def test_examples(self):
        output = self.work/"sample"
        args = [sys.executable, "-B", str(PACK), "--preview", str(output)]
        subprocess.run(args, check=True, capture_output=True)
        self.assertEqual({f.stem for f in (output/"v1").glob("*.json")}, FILES)
        for f in (output/"v1").iterdir():
            self.assertEqual(f.read_bytes(), (ROOT/"api/preview/v1"/f.name).read_bytes())
            self.assertEqual(f.read_bytes(), (PUBLIC/"examples/v1"/f.name).read_bytes())
        self.assertNotEqual(subprocess.run(args,capture_output=True).returncode,0)

    def test_discovery_and_routing(self):
        files = examples()
        index, spec = files["index.json"], files["openapi.json"]
        self.assertTrue(index["preview"])
        paths = {"/v1/"+key+".json" for key in FILES-{"index"}}
        self.assertEqual({e["path"] for e in index["endpoints"]}, paths)
        self.assertEqual(set(spec["paths"]), paths|{"/v1/"})
        routing = (ROOT/"ops/api.nginx.example").read_text()
        allow = re.search(r"location ~ \^/v1/\(([^)]+)\)",routing).group(1)
        self.assertEqual(set(allow.split("|")), FILES-{"index"})
        self.assertEqual(routing.count("location = /v1"),1)
        self.assertIn("location = /v1/ { try_files /v1/index.json =404; }",routing)
        for path, methods in spec["paths"].items():
            self.assertEqual(set(methods),{"get"})
            guide = methods["get"]["externalDocs"]["url"].split("moosematrix.com/")[1]
            self.assertTrue((PUBLIC/guide/"index.html").is_file())
            model = methods["get"]["responses"]["200"]["content"]["application/json"]["schema"]["$ref"].split("/")[-1]
            data = files[path.split("/")[-1] or "index.json"]
            required = spec["components"]["schemas"][model]["required"]
            self.assertLessEqual(set(required),set(data))
        for ref in re.findall(r'#/components/schemas/(\w+)',json.dumps(spec)):
            self.assertIn(ref,spec["components"]["schemas"])

    def test_field_tables_and_credits(self):
        files = examples()
        for path, key in [("advisories","advisories"),("economy","economy"),("hn-topics","hn_topics")]:
            html = (PUBLIC/"api"/path/"index.html").read_text()
            rows = re.findall(r'<th scope="row"><code>(\w+)</code></th><td>(\w+)</td>',html)
            expected = {k:{str:'string',list:'array',int:'integer'}[type(v)] for k,v in files[key+".json"].items()}
            self.assertEqual(dict(rows),expected)
            self.assertEqual(len(rows),len(expected))
        for path in ["economy","attribution"]:
            html = (PUBLIC/"api"/path/"index.html").read_text()
            for notice in NOTICES:
                self.assertIn(notice,html)
            self.assertIn("[YYYY-MM-DD]</p>\n  <p>"+NOTICES[0],html)
        self.assertIn('https://apps.moosematrix.com/m2/',(PUBLIC/"apps/moose-money/index.html").read_text())

    def setup_tree(self):
        for folder in ("docs/src","api/preview","tools"):
            shutil.copytree(ROOT/folder,self.work/folder)
        shutil.copy2(ROOT/"docs/build.sh",self.work/"docs/build.sh")
        return self.work/"docs"

    def build(self, mode, *args, ok=True):
        result = subprocess.run(["sh","docs/build.sh",mode,*args],cwd=self.work,capture_output=True)
        self.assertEqual(result.returncode==0,ok,result.stderr)
        if ok:
            subprocess.run([sys.executable,"-B","tools/check.py",mode if mode!="preview" else "public"],
                           cwd=self.work,check=True,capture_output=True)

    def test_preview_and_staging(self):
        docs=self.setup_tree()
        self.build("preview")
        self.build("staging")
        for f in PUBLIC.rglob("*"):
            if f.is_file():
                self.assertEqual(f.read_bytes(),(docs/"public"/f.relative_to(PUBLIC)).read_bytes())
        for p in (docs/"staging").rglob("*.html"):
            self.assertEqual(p.read_text().count('/theme?set='),3)
        self.assertIn("prefers-color-scheme: dark",(docs/"staging/theme.css").read_text())
        self.assertIn('X-Robots-Tag "noindex" always',(ROOT/"ops/docs.nginx.example").read_text())
        self.assertIn("View sample",(docs/"staging/api/index.html").read_text())

    def simulated_generation(self, hn=True):
        # Model file availability and route references for build tests only.
        target=self.work/"mock/v1"
        target.mkdir(parents=True)
        names=FILES if hn else FILES-{"hn_topics"}
        for name in names:
            stub={"stub":True}
            routes=["/v1/"+n+".json" for n in sorted(names-{"index"})]
            if name=="index":
                stub["endpoints"]=[{"path":p} for p in routes]
            if name=="openapi":
                stub["paths"]={p:{} for p in routes}
            (target/(name+".json")).write_text(json.dumps(stub))
        return target.parent

    def test_full_release(self):
        docs=self.setup_tree()
        self.build("release",self.simulated_generation())
        page=(docs/"release/api/index.html").read_text()
        self.assertIn('href="https://api.moosematrix.com/v1/"',page)
        self.assertNotIn('View sample',page)
        self.assertFalse((docs/"release/examples/v1").exists())
        self.assertIn('href="https://api.moosematrix.com/v1/hn_topics.json"',
                      (docs/"release/api/hn-topics/index.html").read_text())

    def test_optional_feed_absent(self):
        docs=self.setup_tree()
        self.build("release",self.simulated_generation(hn=False))
        self.assertIn('Unavailable',(docs/"release/api/index.html").read_text())
        for p in (docs/"release").rglob("*.html"):
            self.assertNotIn('href="https://api.moosematrix.com/v1/hn_topics.json"',p.read_text())

    def test_release_rejects_preview_missing_or_inconsistent_files(self):
        docs=self.setup_tree()
        self.build("release",self.work/"api/preview",ok=False)
        root=self.simulated_generation()
        (root/"v1/hn_topics.json").unlink()
        self.build("release",root,ok=False)
        (root/"v1/hn_topics.json").write_text("{}")
        (root/"v1/status.json").unlink()
        self.build("release",root,ok=False)
        self.assertFalse((docs/"release").exists())

    def test_offline(self):
        out=self.work/"offline"
        subprocess.run([sys.executable,"-B",str(ROOT/"tools/offline.py"),out],check=True)
        for page in out.rglob("*.html"):
            for href in re.findall(r'(?:href|src)="([^"]+)"',page.read_text()):
                if href.startswith(('https://','#')):
                    continue
                path = (page.parent/href.split("#")[0]).resolve()
                self.assertTrue(path.is_relative_to(out) and path.is_file(),href)

if __name__=="__main__":
    unittest.main()
