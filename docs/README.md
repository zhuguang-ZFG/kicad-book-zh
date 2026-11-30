# docs/ 预览与版式检查稿

本目录保存封面、徽记和章节过渡页的版式检查图，不是书稿正文，也不是 KiCad 操作截图。它们不参与 PDF 构建；页脚页码来自早期版本（`/135`），早于当前 PDF，因此图中的页码只能作为历史对照。

`interactive/` 保存书外交互练习，不参与 PDF 构建，也不替代正文图：二维练习为单文件离线运行；三维演示首次加载需联网取固定版本 Three.js，加载失败时页面内提供离线二维入口。

| 文件 | 用途 |
| --- | --- |
| `preview-cover.png` | 封面版式预览 |
| `emblem-sheet.png` / `emblem-sheet.html` | 徽记样张与对照页 |
| `transition-*.png` | 章节过渡页版式检查稿；含 `check`、`final`、`p037` 等历史轮次 |
| `interactive/ch12-first-power-up.html` | 第 12 章首次上电离线交互练习；覆盖查短路、限流和三段测轨，可切换按教学顺序绘制的白板讲解模式 |
| `interactive/ch12-first-power-up-3d.html` | 第 12 章首次上电三维演示；结构示意，非实际 PCB 坐标；首次加载需联网取 Three.js |

发布前若要保留这些图，应从当前 PDF 重新导出；否则应删除，避免被误认为当前页面或软件截图。
