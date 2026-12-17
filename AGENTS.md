# EN Reading 维护约定

## 目标

让读者在一台常用安卓手机上点开书名即可续读英文原版。优先保证正文准确、页面舒适、长按选词和欧路取词。全站只有 Night、Midnight、Paper 三种暗色，Paper 使用森林绿 #0d1411 和薄荷绿 #8fd3b2。字体和主题在首次绘制时就应为暗色。Font 下方保留五档 Text color，字号 13–34px，随主题保留亮度档位。书架纯文字，当前书优先，读者可调顺序。

正文必须为原生可选 HTML。避免 iframe、画布、手势劫持、额外浮窗和第三方脚本。禁用封面、插画、SVG、内联和远程图片、原书 CSS、脚本。保留斜体、对话、场景间隔和必要的文本标记。移除无关推荐序、作者宣传、版权页和其他书试读，保留小说序章、尾声和有叙事意义的附录。遇到图像承载正文，人工核对并以文字补录。

## 一次增量更新

1. 用户把新 EPUB 放入 raw/new/ 并通知后，由维护者完成其余工作。先读取本文件、README、git status、raw 实际清单、.venv/bin/python scripts/inbox.py list 的待办清单和现有 book-index.md。保护用户未提交改动，不删除或覆盖原件。找书优先作者、出版社、正规商店、授权或公版书库。只导入有权使用的无加密 EPUB，下载后验证 ZIP、OPF 和实际内容，遇到受保护版本记录缺口。
2. 在 catalog.txt 更新书目，固定稳定 ID，不随排序改变。使用 editions.json 的 file 映射用户原文件名，合订本可在本地另存拆分副本。前九项为主计划，其他候选仅在有资源后进书架。未知 EPUB、空章或过期输出触发构建错误时先查原始结构。book-index.md 由脚本生成，不手改状态。
3. 首次维护按 README 安装依赖。新增时运行 `.venv/bin/python scripts/inbox.py review [文件名 ...]`，不指定文件则检查收件箱内全部 EPUB。仅重建已归档作品时运行 `.venv/bin/python scripts/build.py`，该命令跳过 new/。查看每本新书的 .review 报告，对照原目录、spine、每章首尾、章数和异常短章。检查单文件多章、重复标题、遗漏正文与后记。用 include、skip、titles、split、remove 或专用解析规则纠正，补 expected 后重新构建。避免只凭文件名自动删除可能属于正文的内容。版本更换需评估旧进度是否仍能正确映射。
4. 运行 .venv/bin/python scripts/audit.py。抽查手机宽度的首、中、末章。对界面修改验证续读、目录跳转、全屏、选择文字、主题、排序与刷新。tests/mobile.cjs 固定了首版样书用例，书架变化后同步更新测试。真实安卓欧路插件的表现需要实机确认。验收通过后运行 `.venv/bin/python scripts/inbox.py archive`，仅将本批核对过且未变化的 EPUB 无覆盖地移到 raw/。若同名、输入变化或校验失败，保留在 new/ 待处理。归档后重新 build 和 audit，核对 book-index.md。
5. raw 下的 EPUB、.private、.review、密钥、日志、个人设备信息绝不提交。当前 publishing.json 的 encrypt=false，网站 HTML 公开可读，推送前核对公开范围。不要在公共代码内嵌密钥。保护原密钥，丢失时先恢复备份。不要输出或上传解锁卡。审查 git diff、暂存清单和目标远端。按本次授权范围处理线上变更，未授权发布时先确认。只向 en-reading-web 推送，旧仓库不动。不得强推或重写历史。
6. Pages 使用 main 分支 /docs，保留 docs/CNAME 指向 en.xianyue.blog。发布后检查 Pages 状态、实际网址、library.json、章节文件与线上摘要，汇报新增、缺失、异常和未验证项。用户只需要维护 raw/new/ 和说明新增内容，无须手动维护元数据或代码。

## 范围

只实现 P0。保留本地阅读进度、主题、排版和排序。暂不做站内上传、拖入导入、跨设备同步、统计和 AI 功能。计划见 roadmap.md。沟通用中文，代码与注释用英文。
