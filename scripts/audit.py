"""Verify every rendered chapter and keep all sensitive data off the site."""
import base64,json,zipfile
from build import SITE,PRIVATE,RAW,ET,xml,text,AESGCM,tag
secret=(PRIVATE/'library.key').read_bytes().strip() if (PRIVATE/'library.key').exists() else None
cipher=AESGCM(base64.urlsafe_b64decode(secret+b'=')) if secret else None
lib=json.loads((SITE/'library.json').read_text())
seen=set()
for book in lib:
    paragraphs=0
    for i,c in enumerate(book['chapters'],1):
        path=c['path']
        assert path not in seen
        seen.add(path)
        payload=(SITE/path).read_bytes()
        if not book['locked']:
            assert path.endswith('.html')
        if book['locked']:
            assert cipher is not None, 'Restore local key to verify encrypted chapters'
            assert path.endswith('.enc')
            payload=cipher.decrypt(payload[:12],payload[12:],path.encode())
        root=ET.HTML('<article>'+payload.decode()+'</article>').find('body/article')
        assert root is not None and len(root)>0
        for el in root.iter():
            assert tag(el) in 'article p h3 em i b strong sup sub br hr'.split()
            assert not el.attrib or el.attrib=={'class':'break'}
        out=[text(p) for p in root.iter('p')]
        assert out and all(out)
        paragraphs+=len(out)
        if book['id']=='enders-game' and (RAW/'enders-game.epub').exists():
            with zipfile.ZipFile(RAW/'enders-game.epub') as z:
                src=xml(z.read(f'{i+2:02}_c{i:02}.xhtml'))
                assert [text(p) for p in src.findall('.//{*}p')]==out, path
    if paragraphs:
        print(book['id'],len(book['chapters']),paragraphs)
for path in SITE.rglob('*'):
    if not path.is_file():continue
    assert not secret or secret not in path.read_bytes()
    assert path.suffix not in ['.epub','.key']
    if 'books' in path.relative_to(SITE).parts:
        assert path.relative_to(SITE).as_posix() in seen
print('Audit passed.')
