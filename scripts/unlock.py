"""Local only. Never print credentials or add the output to the site."""
from pathlib import Path
import sys,html,os
import qrcode
from qrcode.image.svg import SvgPathImage
from build import PRIVATE
base=sys.argv[1] if len(sys.argv)>1 else 'https://xianyuede.github.io/en-reading-web/'
key=(PRIVATE/'library.key').read_text().strip()
url=base+'#unlock='+key
qr=qrcode.make(url,image_factory=SvgPathImage,box_size=6,border=5).to_string().decode()
out=PRIVATE/'unlock.html'
out.write_text(f'''<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="referrer" content="no-referrer"><title>EN Reading · 个人解锁卡</title>
<style>body{{background:#0d1411;color:#e2ebe6;font:17px/1.7 system-ui;max-width:430px;margin:8vh auto;padding:20px}}svg{{background:white;width:min(100%,290px);height:auto;display:block;margin:28px auto}}a{{color:#8fd3b2}}code{{word-break:break-all;user-select:all}}</style><h1>EN Reading</h1><p>用安卓手机扫码，在平时查词的浏览器中打开。首次解锁后，收藏书架网址即可。</p>{qr}<p>密钥仅供自己使用，请勿分享本页或二维码。</p><p><a href="{html.escape(url)}" rel="noreferrer">在这台设备上打开并解锁</a></p><details><summary>手动输入密钥</summary><code>{key}</code></details></html>''')
os.chmod(out,0o600)
