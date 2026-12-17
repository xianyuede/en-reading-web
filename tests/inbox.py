"""Exercise the queue with isolated copies, never live EPUBs."""
from tempfile import TemporaryDirectory
from pathlib import Path
import shutil, subprocess,sys

ROOT=Path(__file__).resolve().parents[1]
with TemporaryDirectory() as tmp:
    root=Path(tmp)
    for path in ['catalog.txt','publishing.json','editions.json']:
        shutil.copy(ROOT/path,root)
    shutil.copytree(ROOT/'scripts',root/'scripts')
    (root/'docs').mkdir()
    inbox=root/'raw/new'
    inbox.mkdir(parents=True)
    name='the-time-machine.epub'
    source=ROOT/'raw'/name
    shutil.copy(source,inbox/name)
    def run(*args,ok=True):
        result=subprocess.run([sys.executable,'scripts/inbox.py',*args],cwd=root,capture_output=True,text=True)
        assert (result.returncode==0)==ok,result.stderr
    run('list')
    run('review')
    assert (inbox/name).exists() and not (root/'raw'/name).exists()
    (inbox/name).write_bytes(b'changed')
    run('archive',ok=False)
    assert (inbox/name).exists()
    shutil.copy(source,inbox/name)
    (inbox/'pending.epub').write_bytes(b'pending')
    run('archive')
    assert (root/'raw'/name).read_bytes()==source.read_bytes()
    assert (inbox/'pending.epub').exists() and not (inbox/name).exists()
    shutil.copy(source,inbox/name)
    run('review',name,ok=False)
    assert (inbox/name).exists() and (root/'raw'/name).exists()
    run('review','pending.epub',ok=False)
    assert (inbox/'pending.epub').exists()
    print('PASS: validated move, changed source, collision, pending and unmapped files')
