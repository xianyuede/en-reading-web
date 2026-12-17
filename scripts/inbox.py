"""Preview selected new EPUBs, then archive exactly the reviewed files."""
import argparse, hashlib, json, os, subprocess, sys
from pathlib import Path
from build import RAW, REVIEW, ROOT, SITE, build

INBOX=RAW/'new'
RECEIPT=REVIEW/'inbox.json'

def check_file(name):
    if Path(name).name!=name or Path(name).suffix.lower()!='.epub':
        raise ValueError(f'Expected an EPUB filename in raw/new: {name}')
    src=INBOX/name
    if src.is_symlink() or not src.is_file():
        raise ValueError(f'Not a regular EPUB: {src}')
    if os.path.lexists(RAW/name):
        raise FileExistsError(f'Already archived, resolve edition conflict: {name}')
    return src

def digest(path):
    with path.open('rb') as fp:
        return hashlib.file_digest(fp,'sha256').hexdigest()

def snapshot(paths):
    files=paths+[ROOT/x for x in ('catalog.txt','editions.json','publishing.json','book-index.md')]+[SITE/'library.json']
    for rec in json.loads((SITE/'library.json').read_text()):
        files.extend(SITE/ch['path'] for ch in rec['chapters'])
    return {str(p.relative_to(ROOT)):digest(p) for p in files}

def audit():
    subprocess.run([sys.executable,str(ROOT/'scripts/audit.py')],check=True)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=('list','review','archive'),default='list',nargs='?')
    parser.add_argument('files',nargs='*')
    args=parser.parse_args()
    INBOX.mkdir(exist_ok=True)
    if args.action=='list':
        print('\n'.join(sorted(p.name for p in INBOX.iterdir() if p.suffix.lower()=='.epub')) or 'Inbox empty')
        return
    if args.action=='review':
        names=args.files or sorted(p.name for p in INBOX.iterdir() if p.suffix.lower()=='.epub')
        if not names or len(names)!=len(set(names)):
            parser.error('Select at least one distinct EPUB')
        sources=[check_file(n) for n in names]
        original=[digest(p) for p in sources]
        build(sources)
        audit()
        if original!=[digest(p) for p in sources]:
            raise ValueError('Source changed during review')
        RECEIPT.write_text(json.dumps(dict(names=names,hashes=snapshot(sources))))
        print('Inspect .review and reader. Run archive after acceptance.')
        return
    if args.files:
        parser.error('archive uses only the reviewed batch')
    batch=json.loads(RECEIPT.read_text())
    sources=[check_file(n) for n in batch['names']]
    if snapshot(sources)!=batch['hashes']:
        raise ValueError('Reviewed inputs or outputs changed; repeat review')
    audit()
    for src in sources:
        # Atomic no-overwrite on the same volume. Unlink only the identical source.
        dest=RAW/src.name
        os.link(src,dest)
        if not src.samefile(dest):
            raise RuntimeError('Archive verification failed')
        src.unlink()
        print('Archived',src.name)
    RECEIPT.unlink()

if __name__=='__main__':
    main()
