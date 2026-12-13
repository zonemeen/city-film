# city-film · 城市文旅宣传片

用 Codex 把一座城的风景、手艺和味道剪成一支 20 多秒的短片。给出地名、想拍的内容和参考风格，`city-film` 会帮你排分镜、制作画面、挑选值得动起来的镜头，再按配乐剪辑。

| ![象山港的夕阳刚落到山脊上](assets/demo/stills/36.jpg) | ![桃皮上的露珠映出夕阳](assets/demo/stills/37.jpg) | ![整颗奉化水蜜桃放在竹编浅碟里](assets/demo/stills/38.jpg) |
|:---:|:---:|:---:|
| **象山港落日** · 6 帧 | **桃上凝露** · 5 帧 | **奉化水蜜桃** · 52 帧 |

《奉化·山海有味》的第 36–38 镜里，落日的圆弧接上一滴露珠，最后才露出整颗桃子。前两镜合计不到半秒，第三镜停留近两秒。下方的[本地试剪](#本地试剪)可以用这三张 AI 画面重现这组切点。

## 在 Codex 中使用

克隆项目，或下载 ZIP 并解压，进入包含 [SKILL.md](SKILL.md) 的项目根目录。

```sh
git clone https://github.com/zonemeen/city-film.git
cd city-film
```

macOS 或 Linux 用户可以运行以下命令，把技能链接到 Codex 的个人技能目录。

```sh
dest="$HOME/.agents/skills/city-film"
mkdir -p "$HOME/.agents/skills"
if [ -e "$dest" ] || [ -L "$dest" ]; then
  printf '目标已存在，保留原有安装 %s\n' "$dest"
elif [ -f SKILL.md ]; then
  ln -s "$PWD" "$dest"
else
  printf '请先进入 city-film 项目根目录\n'
fi
```

也可以将整个项目复制到 `~/.agents/skills/city-film/`。安装后新开 Codex 会话，输入 `$city-film`。使用链接安装时请保留原目录。

**第一次使用，建议先看分镜。**

```text
$city-film 做一期浙江绍兴的文旅短片，用奉化版的节奏。
让乌篷船、黄酒和本地小吃穿插出现，开头和结尾都回到水乡。
先给我分镜表，标出哪些镜头值得做动态，暂时不生成图片或视频。
```

**选好方向后，可以在同一会话分步推进。**

```text
用 Codex 生成无字底图，先给我看整组选片。
```

```text
用 Google Flow 只试一条乌篷船。船向右缓行，水面有细小涟漪，岸边建筑保持不动。
```

```text
用我提供的配乐完成剪辑。让竹篙入水落在重拍上，另出无字版和三张 3:4 封面。
```

## 五套剪辑预设

地名代表参考作品的剪辑方式。换城市时可以沿用节奏，重新选择当地的地标、人物活动和食物。

| 预设 | 命令行参数 | 正片 | 适合的内容 |
| --- | --- | --- | --- |
| 建水 | `jianshui` | 39 镜 · 20.21 秒 | 跟着一门手艺，从原料看到成品，再走进当地生活 |
| 奉化 | `fenghua` | 39 镜 · 20.21 秒 | 从茶园切到茶盏，从渔港切到餐桌，游玩与美食交替 |
| 西平 | `xiping` | 39 镜 · 20.21 秒 | 用同一地标的晨景和夜色首尾呼应，可另加模型选择片头 |
| 杭州风光 | `hangzhou` | 38 镜 · 23.92 秒 | 用伞面、桥洞、碗沿等相似轮廓连接不同场景 |
| 杭州美食 | `food` | 28 镜 · 24 秒 | 21 道菜穿插 6 个无字特写，最后一记强奏落在全席 |

默认正片为 1920 × 1080 横屏。前三套使用 29 fps，杭州两套使用 24 fps。西平的可选片头另加 72 帧，约 2.48 秒。详见[各段节奏与镜内动作](references/styles.md)和[逐帧预设数据](assets/presets.json)。

## 需要准备什么

| 你想做的事 | 需要的工具或素材 |
| --- | --- |
| 选题、排分镜、写提示词 | 支持 Skills 的 Codex |
| 生成无字底图和封面 | Codex 可用的图像生成工具，也可提供现成图片 |
| 让选中的底图动起来 | 已登录的 [Google Flow](https://flow.google.com/)、可用额度，以及 Codex 可操作的浏览器或已下载的 MP4 |
| 本地分析、剪辑和导出 | Python 3.9+、FFmpeg、FFprobe。Python 脚本仅用标准库，FFmpeg 需支持 `libx264`、`ass`、`edgedetect` 和 `drawgrid` |
| 制作西平式操作演示片头 | macOS、Swift 编译器和 AppKit，仅此步骤需要 |

**不必每张图都生成视频。** 奉化样片用了 37 张独立底图、16 条 Flow 原片，剪成 39 镜。竹筏、撒料和注水适合保留动作，几帧就切走的器物纹理可以静置。Flow 的时长和费用以提交时的界面为准。本地脚本不会上传素材或提交生成任务。

## 本地试剪

准备好 Python、FFmpeg 和 FFprobe 后，在项目根目录运行。示例使用随附的[三镜计划](assets/demo/plan.json)和静帧，无需登录、配乐或生成额度。

```sh
OUT="$HOME/Movies/city-film-demo"
python3 scripts/city_film.py render assets/demo --silent --pack --out "$OUT"
python3 scripts/city_film.py verify assets/demo "$OUT"
```

打开 `$OUT/main.mp4` 查看带字版。预期得到 **960 × 540、29 fps、63 帧** 的静音短片，约 2.17 秒。三镜的 `end` 分别是 6、11、63，表示累计结束帧，单镜时长依次为 6、5、52 帧。再次试剪请更换 `OUT`，脚本会保留已有目录。

若中文字幕显示为方框，将计划里的 `font_zh` 换成本机安装的中文字体，例如思源宋体。默认中英文字体分别为 Songti SC 和 DIN Condensed。

## 制作自己的短片

在独立目录建立项目，避免把个人素材和导出文件混入技能目录。

```sh
P="$HOME/Movies/绍兴-越水人家"
python3 scripts/city_film.py new "$P" --city 绍兴 --title 越水人家 --style fenghua
```

1. **定节奏。** `new` 创建分镜模板 `plan.json` 和素材表 `sources.csv`。按实际城市填写画面和字幕。沿用已知配乐时可以匹配本地音轨。换曲时先找鼓点和乐句，再分配切镜与镜内动作。
2. **准备素材。** 按计划中的 `asset` 编号将底图放进 `stills/`，将选用的动态原片导入 `flow/`。同一素材可以在不同镜头使用不同帧段。
3. **预览和交付。** 底图齐备后可用 `--draft --silent` 预览缺少动态原片的镜头。正式导出前核对地名、字幕、动势和音乐重拍。中途暂停后沿用原项目继续。

[本地制作指南](references/production.md)包含配乐导入、镜头字段、下载归档、预览、正式导出和复核命令。

| 输出 | 文件 |
| --- | --- |
| 带字成片与无字版 | `main.mp4`、`clean.mp4` |
| 分镜总览与时间表 | `board.jpg`、`timeline.csv`、`export.json` |
| 可编辑字幕 | `captions.srt`、`captions.ass` |
| 加上 `--pack` 导出的静音分镜和剪辑素材包 | `clips/`、`edit.zip` |

完整创作流程还可单独生成三款手机封面和简短发布文案。详见[生图与 Flow](references/visuals.md) · [模型选择片头](references/intro.md) · [封面与发布](references/covers.md)。

## 素材与发布

项目附带三张示例帧和预设时间表，配乐、参考视频及 Flow 账号需自行准备。AI 画面可能与实际地标、菜品和季节有差异。发布前请复核事实和素材授权，按平台要求标注 AI 创作。分享 `edit.zip` 前请检查原片、音乐和素材表的可分发范围。
