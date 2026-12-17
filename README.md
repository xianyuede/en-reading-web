# EN Reading

手机优先的英文阅读器。书架、目录和正文使用原生 HTML，静态发布，无远程字体、图片、统计脚本或后端服务。

[进入书架](https://en.xianyue.blog/) · [书目](book-index.md) · [书源](sources.md) · [维护流程](AGENTS.md) · [后续计划](roadmap.md)

## 在手机上读

浏览器直接打开书架，点书名即可阅读。当前关闭加密，所有发布的章节和元数据均公开，无需扫码或登录。

- 点书名或 Resume 继续。阅读页轻触正文显示或隐藏工具栏，长按使用系统选词。右侧依次为排版、全屏、章节目录。
- Aa → Font 下方的 Text color 从左到右有五档字色，最左恢复主题原色，最右为暗灰。字号支持 13–34px。还可调整主题、字体、行距、段距、边距和最大行宽。Paper 是默认森林绿。全屏依赖浏览器支持。
- Reorder 使用上下箭头调整可读书籍的顺序，最近阅读始终显示在最上方。待补资源折叠在 Reading list 中。
- 进度按书分别记住章节、段落及段内滚动比例。localStorage 属于当前浏览器配置和站点来源，关页保留，清除网站数据、换浏览器或换域名会失去原来的进度和解锁状态。请使用普通标签页。GitHub Pages 同账号下的其他项目可能共享来源，正式绑定独立域名可隔离存储。

## 新书入库

新文件只需放进 `raw/new/` 并通知维护者。待处理文件和已归档 EPUB 全部留在本地。

1. 运行 `.venv/bin/python scripts/inbox.py list`，补齐书目及版本映射。
2. 运行 `.venv/bin/python scripts/inbox.py review`。可追加一个或多个原文件名，单独处理已准备好的书。查看 .review 的章节报告和本地预览。预览阶段会生成站点文件，验收前不要提交。
3. 确认无误后运行 `.venv/bin/python scripts/inbox.py archive`。它复核内容摘要及输出，仅归档已验收的一批。相同文件名不会被覆盖。再执行 build 和 audit，确认书目与实际归档一致。

## 本地开发

Python 3.13。原始资源和密钥仅保存在维护机，克隆仓库不会得到两者。重建先恢复原始 EPUB，开启加密时还需恢复原密钥。纯前端预览只需最后一行。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/build.py
.venv/bin/python scripts/audit.py
.venv/bin/python tests/inbox.py
python3 -m http.server 8742 --bind 127.0.0.1 -d docs
```

有本地 Chrome 和 Node Playwright 时，启动上述服务器后运行 `node tests/mobile.cjs`。脚本使用独立的临时浏览器环境。

## 发布结构

- `raw/` 本地输入。脚本解析 OPF 阅读顺序与 EPUB 2 NCX / EPUB 3 导航，按版本规则挑选章节，仅输出允许的正文元素。
- `catalog.txt` 保存书目元数据与默认顺序。`editions.json` 保存文件名映射、章节选择、标题覆盖、拆章与数量校验。首次导入后检查 `.review/`。
- `docs/library.json` 为公开目录，包含书名、章节名、词数、路径和版本。当前 `publishing.json` 使用 `encrypt: false`，正文以公开 HTML 发布。线上无需密钥。GitHub Pages 从 main 分支 /docs 发布，保留 docs/CNAME。Cloudflare 的 en 记录使用 DNS only，CNAME 指向 xianyuede.github.io。
- 若恢复加密，先将旧输出移出发布目录并妥善备份，将 encrypt 设为 true，重新构建和审查，运行 `.venv/bin/python scripts/unlock.py` 生成本地解锁卡。只给明确公开的样书保留 public 标记。重新加密无法撤回已进入 Git 历史的公开版本。
