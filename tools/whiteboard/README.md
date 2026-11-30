# SRT 白板动画（第 12 章）

把 `ch12.srt` 按字幕叙事顺序画成暖米黄纸张底的白板手绘动画。编排沿用
[`geeklee/srt-whiteboard-animation`](https://github.com/geeklee/srt-whiteboard-animation)
（MIT）的分区遮罩与流式笔迹做法；本目录只保存本项目自己的字幕、线稿、标注和构建入口，
不复制上游渲染器。

## 文件

```text
tools/whiteboard/
├── ch12.srt                              # 与 B 站成片一致的 12 条字幕
├── scenes.json                           # parse_srt.py 生成的 3 幕分镜
├── art/ch12-diagram.svg                  # 无文字线稿源文件
├── art/ch12-diagram.png                  # 1672×941 渲染底图
├── annotations/ch12-scene-0*.json        # 区域、顺序、时序、字幕关联
├── build.py                              # 校验 / 逐幕渲染 / 合并
└── assemble.py                           # 纸面补间 + 字幕 + 旁白 + 响度
```

线稿不含任何文字、数字或标签；颜色只保留三个测点的红、橙、蓝概念点缀。成片使用的手部素材基于上游 MIT 素材修改：笔杆标识替换为“小电讲电路”，保留原始透明通道与手部姿态。完整版权与许可文本见 `art/THIRD_PARTY_NOTICES.md`。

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

# 带旁白/字幕的发布版：按 SRT 全局起点补纸面停留 + 烧录字幕 + 混音
python tools/whiteboard/assemble.py --check
python tools/whiteboard/assemble.py --render \
  --audio /path/to/narration.wav \
  --out yuyu-book/dist/ch12-whiteboard-narrated.mp4
```

`build.py` 只产出按幕时长的静默视觉预览；`assemble.py` 负责恢复 SRT 的全局前后间隙、
烧录底部字幕，并把旁白归一化到 -16 LUFS。

上游仓库默认用自带 `.venv`；若已执行过 `scripts/prepare_env.py`，`build.py` 会优先使用它。
没有 `.venv` 时退回当前解释器，因此当前 Python 需要能 `import cv2, av`。

## 成片检查

- 首帧是干净纸底，未提前露线；
- 三幕分别对应 SRT 的 1–5、6–10、11–12 条字幕；
- 每幕最后至少停留 0.5 秒完整画面；
- `python tools/test_whiteboard_annotations.py` 与 `python tools/test_whiteboard_timeline.py` 通过。

## 许可

上游 `srt-whiteboard-animation` 为 MIT；手部素材的完整版权与许可文本见 `art/THIRD_PARTY_NOTICES.md`。本目录的字幕来自本书，线稿与标注由本项目维护。
