# KiCad 从原理到制板

[![CI](https://github.com/zhuguang-ZFG/kicad-book-zh/actions/workflows/ci.yml/badge.svg)](https://github.com/zhuguang-ZFG/kicad-book-zh/actions/workflows/ci.yml)

*CC BY-NC-SA 4.0 © KKiCad 教学组 2026*

## 概览

本书是 KiCad 10.0.x 的中文教学书，覆盖从原理图绘制、PCB 设计、制造输出到调试全流程，以一块 USB 供电的桌面呼吸灯为贯穿全书的教学项目。全书共 15 章、4 篇附录、约 16.3 万字符（6.4 万汉字，按章节 Markdown 源文件统计），含 66 个手绘 SVG 资产，其中 41 幅教学插图（前言 1 幅、正文 40 幅），另有 10 张来源与许可可追溯的实物照片，并附 27 张 KiCad 10 官方界面截图（正文 8 张、附录 A.7 19 张），以及完整的内容检查与构建脚本。书中以一块 USB 呼吸灯（`usb_breath_led`）作为贯穿案例，但**不随书附带成品 KiCad 工程文件**；所有步骤均由读者按章节自行建立。

```bash
# 构建 HTML
cd yuyu-book
PYTHONPATH=. python -m yuyu_book --mermaid source

# 构建 PDF
PYTHONPATH=. python -m yuyu_book --mermaid source --pdf

# 构建 EPUB（需要 Pandoc）
pandoc dist/kicad-book-zh.html -o dist/kicad-book-zh.epub --toc --toc-depth=2 --split-level=1 --lua-filter=epub.lua --css=epub.css --metadata title='KiCad 从原理到制板' --metadata author='KKiCad 教学组' --metadata lang=zh-CN

# 内容检查
python ../tools/check_book.py
```

## 目录

### 第一篇：把电路画成图
- [第 1 章：认识 KiCad——一块板背后的五套文件](第一部分-入门篇/01-认识KiCad.md)
- [第 2 章：原理图第一笔——符号、导线与网络标签](第一部分-入门篇/02-原理图第一笔.md)
- [第 3 章：让原理图可检查——ERC、层次图与设计意图](第一部分-入门篇/03-让原理图可检查.md)
- [第 4 章：从符号到封装——库、封装分配与 BOM](第一部分-入门篇/04-从符号到封装.md)

### 第二篇：把图变成板
- [第 5 章：板框与叠层——机械边界、层栈和设计规则](第二部分-设计篇/05-板框与叠层.md)
- [第 6 章：布局——先放什么，后放什么](第二部分-设计篇/06-布局.md)
- [第 7 章：布线——单端、差分与电源](第二部分-设计篇/07-布线.md)
- [第 8 章：铺铜与电磁兼容——GND、过孔缝合、天线净空](第二部分-设计篇/08-铺铜与电磁兼容.md)
- [第 9 章：DRC 与可制造性——把错误拦在发板前](第二部分-设计篇/09-DRC与可制造性.md)

### 第三篇：把板做出来
- [第 10 章：输出制造文件——Gerber、钻孔与贴片文件](第三部分-制造篇/10-输出制造文件.md)
- [第 11 章：打样与组装——从下单到首件验证](第三部分-制造篇/11-打样与组装.md)
- [第 12 章：焊接、调试与返修——让第一块板亮起来](第三部分-制造篇/12-焊接调试与返修.md)

### 第四篇：把流程做成系统
- [第 13 章：仿真与电路验证——ngspice、模型与结果证据](第四部分-进阶篇/13-仿真与电路验证.md)
- [第 14 章：自定义库与团队规范——符号、封装、3D 与 KLC](第四部分-进阶篇/14-自定义库与团队规范.md)
- [第 15 章：自动化与插件——kicad-cli、Python API 与 CI](第四部分-进阶篇/15-自动化与插件.md)

### 附录
- [A：快捷键与界面速查](附录/A-快捷键与界面速查.md)
- [B：文件格式与工程结构](附录/B-文件格式与工程结构.md)
- [C：常见错误与排查表](附录/C-常见错误与排查表.md)
- [D：术语表](附录/D-术语表.md)

## 关键特性

- ✅ 15 章约 16.3 万字符（6.4 万汉字）中文内容，流程可复现，关键器件选型由读者锁定；
- ✅ 66 个手绘 SVG 资产，其中 41 幅教学插图（前言 1 幅、正文 40 幅）；
- ✅ 10 张实物照片覆盖器件、PCB、组装与调试工具，作者与许可证可追溯；
- ✅ 27 张 KiCad 10 官方界面截图（正文 8 张、附录 A.7 19 张），来源与许可证可追溯；
- ✅ 符合 KiCad 10.0.8 官方文档与社区规范，标注版本差异；
- ✅ 单文件 HTML 与 PDF 均已构建；HTML 便于检索，PDF 便于打印；
- ✅ 内容事实检查脚本，自动验证引脚映射、文件存在性、格式约束；
- ✅ 基于 yuyu-book 构建器，HTML 与 PDF 均可本地重建；EPUB 可由 Pandoc 从 HTML 转换。

## 已通过检查

- 内容事实检查通过（ATtiny85 引脚映射、KiCad 10.0 CLI 参数、公式）；
- 第 7、8 章的信号完整性数字（带宽、时延门限、拐角/残桩电容、微带阻抗、3h/3w）由 `check_book.py` 从同一组常数反算，17 个变异用例证明闸门会红；
- 所有插图引用存在，符合 SVG 安全契约（无脚本/样式/id/href）；
- 制造文件命令与 KiCad 10.0 CLI 文档逐项核对；
- ERC/DRC 规则与流程按官方文档整理；
- 参考来源在来源页列出；v0.1.5 发布 PDF 无空白页，共 210 页、228 个书签（CI 构建，run 46368057349）；本地开发构建 211 页、228 个书签。

## 构建产物

- HTML：`yuyu-book/dist/kicad-book-zh.html`（约 6.7MB，单文件可离线阅读）；
- PDF：发布版 210 页，约 26.6MB，228 个书签（新增 203 个小节入口），见 [Releases](https://github.com/zhuguang-ZFG/kicad-book-zh/releases/latest)；本地重建输出为 `yuyu-book/dist/kicad-book-zh.pdf`（Windows 字体环境下 211 页、约 15.0MB，不作为发布件）；
- EPUB：`yuyu-book/dist/kicad-book-zh.epub`（约 4.4MB，由 Pandoc 从单文件 HTML 转换；CI 构建并校验包结构与内部链接）；
- 交互附件：[第 12 章首次上电练习](docs/interactive/ch12-first-power-up.html)，离线单文件，含按教学顺序逐步绘制的白板讲解模式，书外可选练习，不进入 PDF；
- 三维演示：[第 12 章首次上电三维演示](docs/interactive/ch12-first-power-up-3d.html)，结构示意（非实际 PCB 坐标），支持指针与键盘旋转、缩放；首次加载需联网取固定版本 Three.js，加载失败可在页面内退回离线二维练习；
- 演示视频：[第 12 章首次上电三维演示录屏](https://github.com/zhuguang-ZFG/kicad-book-zh/releases/download/v0.1.5-media/ch12-first-power-up-3d-demo.mp4)（24.8 秒，1280×960，H.264 MP4，无旁白；见独立补充 Release，不进入 PDF）；
- 视频系列：[KiCad 10｜从入门到精通](https://space.bilibili.com/409227896/lists?sid=9701113)（B 站合集，12 集，覆盖第 1–12 章；逐章发布记录见 [`yuyu-book/PUBLISHED.md`](yuyu-book/PUBLISHED.md)）；
- 插图：`yuyu-book/illustrations/`，包含可独立引用的 SVG 与已署名的实物照片；官方截图在 `yuyu-book/screenshots/`；
- 案例：`usb_breath_led` 为书中教学案例，不随书附带工程文件。

## 许可

本书采用 CC BY-NC-SA 4.0 许可。KiCad 是 KiCad 项目的商标，本书是独立教学作品，非官方出版物。器件参数与制造能力以数据手册和厂家公开资料为准。
