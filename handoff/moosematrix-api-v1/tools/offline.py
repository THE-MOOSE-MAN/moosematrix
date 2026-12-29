"""Make a disposable review copy with local links. The served site keeps clean URLs."""
import os
import re
import shutil
import sys
from pathlib import Path

site=Path(__file__).resolve().parents[1]/'docs/public'
out=Path(sys.argv[1])
if out.exists():
    raise SystemExit('Choose an empty destination path that does not exist.')
shutil.copytree(site,out)
for page in out.rglob('*.html'):
    def relative(match):
        path,sep,fragment=match['path'].partition('#')
        target=out / path[1:]
        if target.is_dir():
            target=target/'index.html'
        if not target.is_file():
            raise ValueError('Missing target '+str(target))
        href=Path(os.path.relpath(target,page.parent)).as_posix()
        return match['attr']+'="'+href+sep+fragment+'"'
    data=page.read_text(encoding='utf8')
    data=re.sub(r'(?P<attr>href|src)="(?P<path>/(?!/)[^"]*)"',relative,data)
    page.write_text(data,encoding='utf8')
