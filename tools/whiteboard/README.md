# 白板与旁白成片（第 1–12 章）

本目录保存第 1–12 章视频的成片脚本与素材。第 12 章把 `ch12.srt` 按字幕叙事顺序画成
暖米黄纸张底的白板手绘动画，编排沿用
[`geeklee/srt-whiteboard-animation`](https://github.com/geeklee/srt-whiteboard-animation)
（MIT）的分区遮罩与流式笔迹做法；其余章节使用各自独立的旁白成片脚本。本目录只保存
本项目自己的字幕、线稿、标注和构建入口，不复制上游渲染器。

## 文件

```text
tools/whiteboard/
├── ch01_episode.py … ch11_episode.py     # 第 1–11 章旁白成片与投稿封面
├── ch12.srt                              # 与 B 站成片一致的 12 条字幕
├── scenes.json                           # 与 ch12.srt 对齐的 3 幕分镜
├── art/ch12-diagram.svg                  # 无文字线稿源文件
├── art/ch12-diagram.png                  # 1672×941 渲染底图
├── art/drawing-hand.png                  # 手部素材（基于上游 MIT 素材修改）
├── art/THIRD_PARTY_NOTICES.md            # 版权与许可全文
├── annotations/ch12-scene-0*.json        # 区域、顺序、时序、字幕关联
├── build.py                              # 校验 / 逐幕渲染 / 合并
├── assemble.py                           # 纸面补间 + 字幕 + 标号/公式 + 旁白 + 响度
├── package.py                            # 片头/片尾 + HUD 单遍封装成片
├── cover.py                              # 16:9 / 4:3 投稿封面
└── music.py                              # 原创合成 BGM
```

线稿不含任何文字、数字或标签；颜色只保留三个测点的红、橙、蓝概念点缀。成片使用的手部素材基于上游 MIT 素材修改：笔杆标识替换为“小电讲电路”，保留原始透明通道与手部姿态。完整版权与许可文本见 `art/THIRD_PARTY_NOTICES.md`。

成片字幕按语义给关键词着色（橙色＝当前步骤/测点，红色＝危险，绿色＝合格），
左侧五步导轨随旁白推进，测点标注、电流脉冲和实测读数面板叠在视频上；线稿本身仍不含文字。
片头用风险句做钩子，片尾给出“下一章”提示。动效节奏参考 Remotion
`TransitionSeries` 文档，以及第三方整理的 3Blue1Brown / Veritasium conventions
文档中的“同一时间只强调一个对象”原则；这是手法参考，不代表对具体创作者视频的复现，
也没有留存提升的量化结论。

## 命令

```bash
# 只校验标注：画布、区域、顺序、字幕、时序、结尾停留
python tools/whiteboard/build.py --check

# 渲染并合并（需要上游 skill 的依赖：opencv-python、numpy、av、Pillow）
# 线稿清晰，固定用 --ink-path skeleton，避免上游 grid 空掩码分支的已知参数错误
WHITEBOARD_SKILL=/path/to/srt-whiteboard-animation \
  python tools/whiteboard/build.py --render


# 默认输出
# yuyu-book/dist/ch12-whiteboard.mp4

# 带片头/片尾的发布版：单遍编码，字幕只烧录一次并整体后移 2.5 秒
python tools/whiteboard/package.py --check --audio /path/to/narration.wav
python tools/whiteboard/package.py --render \
  --audio /path/to/narration.wav \
  --out yuyu-book/dist/ch12-whiteboard-final.mp4

# 单独输出不带片头片尾的旁白版（仍是有效中间产物）
python tools/whiteboard/assemble.py --check --audio /path/to/narration.wav
python tools/whiteboard/assemble.py --render \
  --audio /path/to/narration.wav \
  --out yuyu-book/dist/ch12-whiteboard-narrated.mp4
```

`build.py` 默认把三幕片段写到 `yuyu-book/dist/whiteboard-scenes/`，`assemble.py` 与
`package.py` 默认也从这里读取。若 `build.py` 用了自定义 `--out`，片段会写到该输出的同级
`whiteboard-scenes/`，此时给 `assemble.py`/`package.py` 传 `--scenes <该目录>`。

两条 `--check` 都会读取 3 个场景片段和旁白 WAV 来核对时间轴；两者缺一都会报错。

`build.py` 只产出按幕时长的静默视觉预览；`assemble.py` 恢复 SRT 的全局前后间隙、
烧录底部字幕、电气标号和公式卡，并把旁白归一化到 -16 LUFS；`package.py` 直接由静默分镜和旁白一次性
合成片头（2.5 秒）、正文、片尾（3.0 秒），字幕整体后移 2.5 秒，因此不会在已烧录
字幕的成片上重复叠加字幕。

上游仓库默认用自带 `.venv`；若已执行过 `scripts/prepare_env.py`，`build.py` 会优先使用它。
没有 `.venv` 时退回当前解释器，因此当前 Python 需要能 `import cv2, av`。

## 第 1–11 章旁白成片

`ch01_episode.py` 至 `ch11_episode.py` 是已发布第 1–11 章的成片脚本，与第 12 章的 SRT
流水线相互独立。每章脚本自带分镜绘制、`edge-tts` 旁白、ASS 字幕、BGM 混音和 x264
封装；第 9–11 章还输出 16:9 / 4:3 投稿封面。默认只绘制素材、合成旁白和字幕，加
`--render` 才编码 MP4。

依赖：`ffmpeg`、`ffprobe`、`edge-tts` 命令在 `PATH` 中；Python 需要 `numpy` 与 `Pillow`。
编码时 BGM 从 `.tmp/bili/background.wav` 读取，先用 `music.py` 生成，时长要覆盖成片：

```bash
python tools/whiteboard/music.py --duration 240
python tools/whiteboard/ch01_episode.py --render

# 第 4–11 章可覆盖输出与编码参数
python tools/whiteboard/ch09_episode.py --render \
  --out yuyu-book/dist/ch09-bilibili-master.mp4
```

第 1–8 章默认写到 `yuyu-book/dist/chXX-whiteboard-final.mp4`，第 9–11 章默认写到
`yuyu-book/dist/chXX-bilibili-master.mp4`（并生成同名封面）。第 4–8 章默认 CRF 18 /
AAC 192k，第 9–11 章默认 CRF 14 / AAC 256k；`--out/--crf/--aac` 均可覆盖。旁白 WAV
缓存在 `.tmp/chXX/audio/`，删除对应文件即可重新合成。

## 成片检查

- 首帧是干净纸底，未提前露线；
- 三幕分别对应 SRT 的 1–5、6–10、11–12 条字幕；
- 每幕最后至少停留 0.5 秒完整画面；
- `python tools/test_whiteboard_annotations.py` 与 `python tools/test_whiteboard_timeline.py` 通过。

## 许可

上游 `srt-whiteboard-animation` 为 MIT；手部素材的完整版权与许可文本见 `art/THIRD_PARTY_NOTICES.md`。本目录的字幕来自本书，线稿与标注由本项目维护。

## B 站投稿

```bash
# 封面：16:9 源图 + 4:3 安全区
python tools/whiteboard/cover.py
python tools/whiteboard/cover.py --ratio 4x3

# 原创合成 BGM（本地生成，无第三方采样）
python tools/whiteboard/music.py

# 更高质量的投稿母版（默认仍是 CRF 18 / AAC 192k）
python tools/whiteboard/package.py --render --crf 14 --aac 256k \
  --music .tmp/bili/background.wav --music-gain -20 \
  --audio .tmp/bili/narration.wav \
  --out yuyu-book/dist/ch12-bilibili-master.mp4
```

BGM 从正文 0:02.5 进入，片头 2.5 秒留白；投稿标题、简介、章节时间点、标签和分区建议见
`yuyu-book/dist/ch12-bilibili.md`。上传母版后由 B 站转码；不要直接拿 CRF 18 的预览成片当母版。

场景纸面闪光和卡片扫光由 `assemble.py` 的 overlay ASS 生成，不需要额外的 ffmpeg 参数。

已发布：<https://www.bilibili.com/video/BV1jN1vzdE2z/>（BVID `BV1jN1vzdE2z`）；
发布索引见 `yuyu-book/PUBLISHED.md`。
