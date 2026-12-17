"""Compile a reviewed EPUB shelf into a static HTML library."""
import base64, hashlib, html, json, os, posixpath, re, secrets, sys, zipfile
from pathlib import Path
from urllib.parse import unquote
from lxml import etree as ET
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = Path(__file__).resolve().parents[1]
RAW, SITE, REVIEW, PRIVATE = (ROOT / n for n in ('raw','docs','.review','.private'))
SKIP = re.compile(r'^(cover|title[- ]?page|half[- ]?title|copyright|imprint|colophon|uncopyright|toc|table of contents|contents|preface|foreword|introduction|praise|about the (author|publisher)|also by|endnotes|acknowledg[e]?ments|dedication|teaser|advertisement|publisher.s note|newsletter|index|frontispiece)(\b|\d|_)',re.I)
DROP = set('head script style svg img picture figure figcaption canvas audio video iframe object embed button form input nav noscript math template'.split())
BLOCKS = set('p li blockquote pre h1 h2 h3 h4 h5 h6 div section article main hr'.split())

def tag(x):
    return x.tag.rsplit('}',1)[-1].lower() if isinstance(x.tag,str) else ''

def kind(x):
    return x.get('{http://www.idpf.org/2007/ops}type', x.get('epub:type','')).split()

def text(x):
    return ' '.join(''.join(x.itertext()).split())

def xml(data):
    return ET.fromstring(data,ET.XMLParser(resolve_entities=False,load_dtd=False,no_network=True,remove_comments=True))

def path(base,href):
    return posixpath.normpath(posixpath.join(posixpath.dirname(base),unquote(href.split('#')[0])))

def clean(node):
    t=tag(node)
    if not t or t in DROP or 'noteref' in kind(node) or 'hidden' in node.attrib:
        return ''
    if t in ('br','hr'):
        return '<'+t+'>'
    content=html.escape(node.text or '') + ''.join(clean(child)+html.escape(child.tail or '') for child in node)
    if t in ('em','i','b','strong','sup','sub'):
        return f'<{t}>{content}</{t}>'
    if t in BLOCKS and content.strip():
        if re.search(r'<(?:p|h3|hr)[ >]',content):
            return content
        if not re.sub('<[^>]+>','',content).strip():
            return ''
        name='h3' if t in ('h1','h2','h3','h4','h5','h6') else 'p'
        cls=' class="break"' if re.search(r'\b(nonindent1|spacebefore|scene-break)\b',node.get('class','')) else ''
        return f'<{name}{cls}>{content.strip()}</{name}>'
    return content

def parse(src,rule):
    with zipfile.ZipFile(src) as z:
        if sum(i.file_size for i in z.infolist()) > 300_000_000 or len(z.infolist())>15000:
            raise ValueError('Oversize EPUB, inspect before import')
        root=xml(z.read('META-INF/container.xml')).find('.//{*}rootfile').get('full-path')
        opf=xml(z.read(root))
        manifest={i.get('id'):path(root,i.get('href')) for i in opf.findall('.//{*}manifest/{*}item')}
        titles={}
        for item in opf.findall('.//{*}manifest/{*}item'):
            nav=manifest[item.get('id')]
            if 'nav' in item.get('properties','').split():
                for group in xml(z.read(nav)).findall('.//{*}nav'):
                    if 'toc' in kind(group):
                        for a in group.findall('.//{*}a'):
                            titles.setdefault(path(nav,a.get('href','')),text(a))
            if nav.endswith('.ncx'):
                for point in xml(z.read(nav)).findall('.//{*}navPoint'):
                    ref=point.find('{*}content')
                    if ref is not None:
                        titles.setdefault(path(nav,ref.get('src')),text(point.find('{*}navLabel')))
        chapters=[]
        skipped=[]
        spine=[manifest[n.get('idref')] for n in opf.findall('.//{*}spine/{*}itemref')]
        if 'include' in rule:
            if not set(rule['include']).issubset(spine):
                raise ValueError('Review include list after edition change')
            skipped=[p for p in spine if p not in rule['include']]
            spine=rule['include']
        for file in spine:
            if file in rule.get('skip',[]):
                skipped.append(file)
                continue
            doc=xml(z.read(file))
            body=doc.find('.//{*}body')
            if body is None:
                raise ValueError('Missing body: '+file)
            title=titles.get(file,'')
            heads=[text(x) for x in body.iter() if tag(x) in ('h1','h2','h3') and text(x)]
            title=rule.get('titles',{}).get(file,title or (heads[0] if heads else ''))
            if 'include' not in rule and (SKIP.match(Path(file).stem) or SKIP.match(title) or any(SKIP.match(k) for k in kind(body))):
                skipped.append(file)
                continue
            for selector in rule.get('remove',{}).get(file,[]):
                for element in body.xpath(selector):
                    element.getparent().remove(element)
            raw=clean(body).replace('\ufeff','').replace('\xad','').strip()
            raw=re.sub(r'^(?:<h3>.*?</h3>\s*)+','',raw,flags=re.S)
            if not title:
                title=f'Chapter {len(chapters)+1}'
            parts=[(title,raw)]
            split=rule.get('split',{}).get(file)
            if split:
                marker='<p>'+split['before']
                if raw.count(marker)!=1:
                    raise ValueError('Check chapter boundary: '+file)
                before,after=raw.split(marker)
                parts=[(title,re.sub(r'<p>\*+</p>\s*$','',before)),(split['title'],marker+after)]
            for title,raw in parts:
                fragment=ET.HTML('<article>'+raw+'</article>').find('.//article')
                if text(fragment) and not fragment.findall('.//p'):
                    raw='<p>'+raw+'</p>'
                entries=[text(x) for x in fragment.iter('p') if text(x)] or [text(fragment)]
                words=len(text(fragment).split())
                if not words:
                    raise ValueError('Review empty chapter: '+file)
                chapters.append((file,title,raw,words,entries))
        if not chapters or len(chapters)!=rule.get('expected',len(chapters)):
            raise ValueError(f'{src.name}: unexpected chapter count {len(chapters)}')
        return chapters,skipped

def key():
    PRIVATE.mkdir(exist_ok=True,mode=0o700)
    f=PRIVATE/'library.key'
    if not f.exists():
        if list((SITE/'books').glob('*/*.enc')):
            raise ValueError('Restore the original library.key first')
        with os.fdopen(os.open(f,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'w') as out:
            out.write(secrets.token_urlsafe(32))
    return f.read_text().strip()

def encrypt(dest,data,secret):
    aes=AESGCM(base64.urlsafe_b64decode(secret+'='))
    aad=dest.relative_to(SITE).as_posix().encode()
    if dest.exists():
        blob=dest.read_bytes()
        if aes.decrypt(blob[:12],blob[12:],aad)==data:
            return
    nonce=os.urandom(12)
    dest.write_bytes(nonce+aes.encrypt(nonce,data,aad))

def build(incoming=()):
    REVIEW.mkdir(exist_ok=True)
    entries=[line.split('|') for line in (ROOT/'catalog.txt').read_text().splitlines() if line and not line.startswith('#')]
    rules=json.loads((ROOT/'editions.json').read_text())
    ids=[e[0] for e in entries]
    assert len(ids)==len(set(ids)) and all(re.fullmatch('[a-z0-9-]+',i) for i in ids)
    files={rules.get(i,{}).get('file',i+'.epub'):i for i in ids}
    assert len(files)==len(ids)
    pending={p.name:p for p in incoming}
    extra=[f.name for f in RAW.rglob('*') if f.suffix.lower()=='.epub' and 'new'!=f.relative_to(RAW).parts[0] and f.relative_to(RAW).as_posix() not in files]
    extra.extend(set(pending)-set(files))
    if extra:
        raise ValueError('Map new EPUBs in catalog.txt / editions.json: '+str(extra))
    protect=json.loads((ROOT/'publishing.json').read_text())['encrypt']
    assert type(protect) is bool
    plan=[]
    rows=[]
    expected=set()
    for pos,(slug,en,cn,author,level,tags,desc) in enumerate(entries,1):
        rule=rules.get(slug,{})
        file=rule.get('file',slug+'.epub')
        src=pending.get(file,RAW/file)
        status='缺'
        record=dict(id=slug,title=en,author=author,chapters=[])
        if src.is_file():
            secret=key() if protect and not rule.get('public') else None
            record['locked']=bool(secret)
            chapters,skipped=parse(src,rule)
            folder=SITE/'books'/slug
            folder.mkdir(exist_ok=True,parents=True)
            summary=[src.name, 'Skipped: '+', '.join(skipped)]
            for idx,(name,title,raw,count,paras) in enumerate(chapters,1):
                dest=folder/(f'{idx:03}.html'+('.enc' if secret else ''))
                data=raw.rstrip().encode()
                if secret:
                    encrypt(dest,data,secret)
                else:
                    dest.write_bytes(data)
                expected.add(dest)
                record['chapters'].append(dict(title=title,words=count,path=dest.relative_to(SITE).as_posix(),v=hashlib.sha256(dest.read_bytes()).hexdigest()[:12]))
                summary.append(f'{idx:02} {name} | {title} | {count} words | {len(paras)} paragraphs'+(' | CHECK SHORT' if count<160 else '')+f'\n  {paras[0][:80]} ... {paras[-1][-80:]}')
            (REVIEW/(slug+'.txt')).write_text('\n'.join(summary))
            status=f'有 · {len(chapters)} 章'+('（重建）' if rule.get('rebuilt') else '')
            print(slug,status,sum(c['words'] for c in record['chapters']),'words',len(skipped),'skipped')
        if pos<=9 or src.is_file():
            plan.append(record)
        rows.append(f'| {pos:02} | {en} | {cn} | {status} | {level} | {tags} | {desc} | '+(f'`{file}`' if src.is_file() else '—')+' |')
    stale=[p for p in (SITE/'books').rglob('*') if p.is_file() and p not in expected and p.name!='.DS_Store']
    if stale:
        raise ValueError('Review stale files before publishing: '+str(stale))
    (SITE/'library.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n')
    (ROOT/'book-index.md').write_text(f'''# 英文书库

本地 raw 已收录 **{sum(bool(r['chapters']) for r in plan)}** 本，共登记 **{len(entries)}** 本。前 9 本为主计划，其他为系列补充、备选和样书。难度为主观估计，1 最易、5 最难。＊为暂译。原始文件仅保存在本地。

新增 EPUB 放入 `raw/new/`，核验后归档至 `raw/`。本表由脚本生成。书源与版本见 [sources.md](sources.md)。

| # | 英文名 | 中文名 | raw 状态 | 难度 | 标签 | 概述 | 本地文件 |
|---|---|---|---|---|---|---|---|
'''+ '\n'.join(rows)+'\n')

if __name__=='__main__':
    build()
