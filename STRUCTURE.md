# 仓库结构

本文是本书的开发规范、版本管理和交付说明，面向贡献者。

## 目录结构

```text
usb_breath_led/             # 读者按章节建立的工程（不随书附带）
├── usb_breath_led.kicad_pro
├── usb_breath_led.kicad_sch
├── usb_breath_led.kicad_pcb
├── ...
└── fab/                     # 参考制造输出

第一部分-入门篇/             # 第一篇章节
第二部分-设计篇/             # 第二篇章节
第三部分-制造篇/             # 第三篇章节
第四部分-进阶篇/             # 第四篇章节
附录/                       # 附录

.github/workflows/ci.yml      # 测试、检查与 HTML/PDF 构建

yuyu-book/                   # yuyu-book 构建器
├── yuyu_book/               # Python 包
├── manifest.json            # 书结构定义
├── sources.json             # 来源与参考引用
├── requirements.txt         # 构建与 PDF 依赖
├── illustrations/           # 手绘 SVG、实物照片与许可说明
├── screenshots/             # KiCad 10 官方界面截图与来源表（CC BY 3.0 / GPLv3+）
├── PUBLISHED.md             # B 站视频发布索引与逐章核实记录
└── dist/                    # 构建产物，不提交

tools/                       # 开发脚本
├── ink.py                   # 手绘 SVG 生成器
├── make_emblems.py          # 生成章节徽章
├── make_plates.py           # 生成篇题与封面
├── make_figures.py          # 生成正文插图
├── check_book.py            # 内容事实检查（含信号完整性数字反算）
├── check_epub.py            # 构建后 EPUB 包结构与内部链接检查
├── test_claims.py           # 声明措辞回归测试
├── test_usb_diagnostics.py  # USB 诊断措辞回归测试
├── test_book_metadata.py    # HTML 元数据与图号回归测试
├── test_readme_links.py     # README 相对链接回归测试
├── test_pdf_cleanup.py      # PDF 浏览器异常关闭回归测试
├── test_pdf_layout.py       # 构建后 PDF 版式回归（孤立尾页/表格代码名）
├── test_si_numbers.py       # 信号完整性数字闸门的变异测试
├── test_epub_css.py         # EPUB 窄屏样式回归（长代码词换行/表格溢出）
├── test_epub_filter.py      # EPUB 过滤器锚点与 SVG 语义回归（需 pandoc、bs4 与 lxml）
├── test_interactive_3d.py   # 第 12 章三维演示回归（断电/上电/短路/键盘）
├── test_interactive_whiteboard.py  # 第 12 章白板讲解回归（步骤顺序与测点揭示）
├── test_whiteboard_annotations.py  # SRT 白板标注回归（区域/顺序/字幕/时序）
├── test_whiteboard_timeline.py     # 旁白成片时间轴回归（补间/字幕/总长）
└── whiteboard/              # 第 1–12 章视频素材与构建脚本
    ├── ch01_episode.py … ch11_episode.py  # 第 1–11 章旁白成片与投稿封面
    ├── ch12.srt             # 12 条字幕
    ├── scenes.json          # 3 幕分镜与时长
    ├── build.py             # 校验、逐幕渲染、合并
    ├── assemble.py          # 纸面补间、字幕烧录、旁白混音
    ├── package.py           # 片头/片尾、章节 HUD、单遍封装成片
    ├── art/                 # 无文字线稿 SVG/PNG
    └── annotations/         # 区域、顺序、时序与字幕关联

docs/                        # 版式检查稿、书外交互页与改进记录（不随书发布）
.gitignore
README.md                    # 读者阅读的使用说明
STRUCTURE.md                 # 本文件
```

上图中的 `usb_breath_led/` 是读者按章节建立的目标结构，不是本仓库现有文件。

## 开发流程

1. 章节内容变更必须同时更新事实检查脚本中的对应规则；
2. 新插图必须符合 SVG 安全契约（无 `<script>`/`<style>`/`id`/`href`/`url()`，全用 `currentColor`），单文件小于 24KB；
3. 所有工具必须用 Python 3.12+ 标准库（除 playwright、pymupdf、numpy、Pillow 与 edge-tts 等视频/构建依赖）；
4. 提交前必须通过以下检查：
   - `python tools/test_claims.py`
   - `python tools/test_usb_diagnostics.py`
   - `python tools/test_readme_links.py`
   - `python tools/test_book_metadata.py`
   - `python tools/test_pdf_cleanup.py`
   - `python tools/test_si_numbers.py`
   - `python tools/test_interactive_whiteboard.py`
   - `python tools/test_whiteboard_annotations.py`
   - `python tools/test_whiteboard_timeline.py`
   - `python tools/test_interactive_3d.py`
   - `python tools/test_epub_css.py`（需 Playwright Chromium）
   - `python tools/test_epub_filter.py`（需 pandoc、bs4 与 lxml）
   - `python tools/check_book.py`
   - `python tools/check_epub.py`（先构建 EPUB）
   - `python tools/test_pdf_layout.py`（先构建 PDF）
   - `cd yuyu-book && PYTHONPATH=. python -m yuyu_book --check --mermaid source`
5. 版本更新时更新 `manifest.json` 中的日期和版本号。
6. 关键词式事实检查必须同时覆盖应拒绝的诊断用语与应接受的否定/解释用语；否定用例应包含自然长表述，并确认同段后续独立诊断仍会触发。
7. README 的本地 Markdown 链接必须由 `check_book.py` 验证目标存在；回归覆盖损坏路径、编码路径与应忽略的外链/代码示例。
8. 书中出现的可计算数字（带宽、时延门限、拐角/残桩电容、阻抗、参考面宽度）必须在 `check_book.py` 里由同一组常数反算；新增这类数字时同时补 `tools/test_si_numbers.py` 的变异用例，证明闸门会红。
9. 第三方 action 的版本必须与官方发行说明核对；主版本、运行时前提与破坏性变更要写进正文，不要只改 YAML。
10. PDF 书签的 H2 小节可用印刷标题位置补定位；该 fallback 必须接收显式 `section_ids`，章、篇、附录等结构锚点缺失仍须中止构建。

## 内容规范

### 术语

- 优先使用中文术语，首次出现标注英文原名（如“设计规则检查（DRC）”）；
- 单位使用公制，英制标注在括号中（如“0.3 mm / 12 mil”）；
- KiCad UI 元素保留英文名称，首次出现给出中文含义；
- 章节标题采用“第 N 章：标题”，附录采用“附录 X：标题”。

### 格式

- 使用完整全角中文标点，中英文、数字之间留半角空格；
- 代码、命令、文件名使用反引号；
- 重要提示使用 `> **提示：**`、`> **警惕：**`、`> **版本差异：**`；
- 表格列对齐，数值项右对齐，文本项左对齐。

### 插图

- 所有示意图使用手绘墨线风格，无渐变、填充图案；
- 插图下方必须有图题，正文首次引用解释含义；
- 真实界面截图只使用 KiCad 官方文档素材，逐张登记来源与许可；正文截图必须对应具体操作步骤，不用示意图冒充截图；
- 代码、命令、文件列表优先用文本，不截图。

## 交付标准

- HTML 构建大小 < 8MB（当前约 6.7MB），单文件、无外部依赖、完全离线可用；
- PDF 构建无错误，书签、目录、页码正确；
- 所有链接、引用、脚注可跳转；
- 所有代码块语法高亮；
- 所有插图对比度 ≥ 4.5:1，适合暗模式自动重绘。
- 书稿 Release 资产为 PDF；书外演示视频（MP4）用独立补充 Release 发布（`--latest=false`，不占用 Latest），不进入书稿，也不触发版本号变更。

## 版本号规则

- 主版本（1.x）：新增章节、重大结构变更；
- 次版本（x.1）：内容更新、错误修正；
- 补丁版本（x.x.1）：拼写、格式、插图修正。
