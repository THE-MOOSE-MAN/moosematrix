"""Optional off-site verification. Uses only the standard library."""
from html.parser import HTMLParser
from pathlib import Path
import json, re, sys, xml.etree.ElementTree as ET
from urllib.parse import urlsplit
mode=sys.argv[1] if len(sys.argv)>1 else 'public'
assert mode in ('public','staging','release')
base=Path(__file__).resolve().parents[1] / 'docs' / mode
assert ('Disallow: /' in (base/'robots.txt').read_text()) == (mode!='release')
urls=set()
targets=[]
ids={}
class Scan(HTMLParser):
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        assert tag not in ('script','iframe','frame','form','embed','object','style','base','audio','video'), (p,tag)
        assert not any(k.startswith('on') or k=='style' for k in d)
        if 'id' in d:
            assert d['id'] not in ids[p], (p,d['id'])
            ids[p].add(d['id'])
        if 'popovertarget' in d:targets.append((p,'#'+d['popovertarget']))
        if 'aria-labelledby' in d:targets.extend((p,'#'+a) for a in d['aria-labelledby'].split())
        for attr in ('src','href'):
            if attr not in d:continue
            v=d[attr]
            host=urlsplit(v).hostname or ''
            if not host or host=='moosematrix.com' or host.endswith('.moosematrix.com'):
                assert not urlsplit(v).path.endswith('.html'), (p,v)
            if v.startswith('/theme?'):
                assert mode!='public' and tag=='a'
                continue
            if v.startswith('https://'):
                assert tag=='a' or d.get('rel')=='canonical', p
                continue
            assert v.startswith(('/','#')) and not v.startswith('//'), (p,v)
            targets.append((p,v))
for p in base.rglob('*'):
    assert not p.is_symlink()
    if p.is_dir(): continue
    assert p.suffix in {'.html','.css','.svg','.webp','.txt','.json','.xml'}
    if p.suffix=='.json': json.loads(p.read_text())
    if p.suffix=='.svg': ET.parse(p)
    if p.suffix=='.css': assert not re.search(r'@import|url\s*\(',p.read_text(),re.I)
    if p.suffix!='.html':continue
    page=p.read_text()
    assert page.count('<h1>')==1 and '{{' not in page and "script-src 'none'" in page
    assert ('name="robots" content="noindex"' in page)==(p.name=='404.html' or mode!='release')
    if mode=='public':
        assert 'id="theme-system" checked' in page and page.count('type="radio"')==3
    else:
        target='/' if p.name=='404.html' else '/'+p.relative_to(base).as_posix()[:-len("index.html")]
        for style in ('system','light','dark'):
            assert 'href="/theme?set='+style+'&amp;to='+target+'"' in page,(p,style)
    ids[p]=set()
    Scan().feed(page)
    if p.name=='index.html':
        route='/'+p.relative_to(base).as_posix()[:-len('index.html')]
        url='https://docs.moosematrix.com'+route
        assert 'rel="canonical" href="'+url+'"' in page
        urls.add(url)
for start,v in targets:
    path,frag=urlsplit(v).path,urlsplit(v).fragment
    out=base / path[1:] if path else start
    if out.is_dir():out=out/'index.html'
    assert out.is_file() and (not frag or frag in ids[out]),(start,v)
assert {a['url'] for a in json.loads((base/'catalog.json').read_text())['pages']}==urls
assert {e.text for e in ET.parse(base/'sitemap.xml').iter() if e.tag.endswith('}loc')}==urls
assert all(u in (base/'llms.txt').read_text() for u in urls)
print(len(ids),'HTML pages,',len(urls),'canonical URLs,',len(targets),'local references OK')
