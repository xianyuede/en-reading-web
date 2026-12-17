# EN Reading

手机优先的英文阅读器。书架、目录和正文使用原生 HTML，静态发布，无远程字体、图片、统计脚本或后端服务。

[进入书架](https://xianyuede.github.io/en-reading-web/) · [书目](book-index.md) · [书源](sources.md) · [维护流程](AGENTS.md) · [后续计划](roadmap.md)

## 在手机上读

首次打开个人书籍，在电脑打开本地 `.private/unlock.html`，用手机扫码，选择常用的浏览器。也可以在浏览器打开书架，点书名后粘贴解锁卡中的密钥。请勿转发解锁卡。公版样书《时间机器》可直接阅读。

- 点书名或 Resume 继续。阅读页轻触正文显示或隐藏工具栏，长按使用系统选词。右侧依次为排版、全屏、章节目录。
- Aa 调整主题、字体、字号、行距、段距、边距和最大行宽。Paper 是默认森林绿。全屏依赖浏览器支持。
- Reorder 使用上下箭头调整可读书籍的顺序，最近阅读始终显示在最上方。待补资源折叠在 Reading list 中。
- 进度按书分别记住章节、段落及段内滚动比例。localStorage 属于当前浏览器配置和站点来源，关页保留，清除网站数据、换浏览器或换域名会失去原来的进度和解锁状态。请使用普通标签页。GitHub Pages 同账号下的其他项目可能共享来源，正式绑定独立域名可隔离存储。
- Aa → Lock private books 可清除该浏览器保存的密钥。只在个人设备上记住密钥。解锁后正文可被获准访问网页的扩展读取。

## 本地开发

Python 3.13。原始资源和密钥仅保存在维护机，克隆仓库不会得到两者。重新构建前请先恢复它们，避免破坏已有版本。纯前端预览只需最后一行。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/build.py
.venv/bin/python scripts/audit.py
.venv/bin/python scripts/unlock.py
python3 -m http.server 8742 --bind 127.0.0.1 -d docs
```

有本地 Chrome 和 Node Playwright 时，启动上述服务器后运行 `node tests/mobile.cjs`。脚本使用独立的临时浏览器环境。

## 发布结构

- `raw/` 本地输入。脚本解析 OPF 阅读顺序与 EPUB 2 NCX / EPUB 3 导航，按版本规则挑选章节，仅输出允许的正文元素。
- `catalog.txt` 保存书目元数据与默认顺序。`editions.json` 保存文件名映射、章节选择、标题覆盖、拆章与数量校验。首次导入后检查 `.review/`。
- `docs/library.json` 为公开目录，包含书名、章节名、词数、路径和版本。个人书籍的 HTML 以 AES-256-GCM 加密，每章独立随机 nonce，路径作为附加认证数据。浏览器用 Web Crypto 解密后直接显示 HTML。书目元数据公开。
- GitHub Pages 从 main 分支的 /docs 发布，推送后无需另建服务器。HTTPS 是在线解密所需条件。解锁卡通过 URL fragment 临时传递密钥，页面立即移除，密钥不会作为 HTTP 请求参数提交。不要将解锁链接存到公开位置。备份 raw 与 .private 到自己的安全存储。
