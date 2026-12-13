# city-film · 城市文旅宣传片

在 Codex、Google Antigravity 或其他支持 Agent Skills 的工具里，把一座城的风景、手艺和味道剪成一支 20 多秒的短片。**只用图片就能完成整片**。图片可以由当前 Agent 生成，也可以用自己的照片。想让部分镜头动起来，还可选用 Seedance、HappyWan、Google Flow 等图生视频服务。

| ![象山港的夕阳刚落到山脊上](assets/demo/stills/36.jpg) | ![桃皮上的露珠映出夕阳](assets/demo/stills/37.jpg) | ![整颗奉化水蜜桃放在竹编浅碟里](assets/demo/stills/38.jpg) |
|:---:|:---:|:---:|
| **象山港落日** · 6 帧 | **桃上凝露** · 5 帧 | **奉化水蜜桃** · 52 帧 |

《奉化·山海有味》的第 36–38 镜里，落日的圆弧接上一滴露珠，最后才露出整颗桃子。前两镜合计不到半秒，第三镜停留近两秒。下方的[本地试剪](#本地试剪)可以用这三张 AI 画面重现这组切点。

## 安装与调用

各平台共用一份 [SKILL.md](SKILL.md)、分镜预设和剪辑脚本。选择你正在用的平台，将完整的 `city-film` 目录放进对应位置。

| 平台 | 个人技能目录中的安装位置 | 如何调用 |
| --- | --- | --- |
| [Codex](https://developers.openai.com/codex/skills/) | `~/.agents/skills/city-film/` | 在新会话输入 `$city-film` |
| [Google Antigravity](https://antigravity.google/docs/skills/) | `~/.gemini/config/skills/city-film/` | 在 Antigravity App 输入 `/city-film` |
| 其他支持 Agent Skills 的工具 | 使用该工具的技能目录，保留 `city-film/SKILL.md` 及其同级文件 | 从技能列表选择，或按工具说明调用 |

只在一个项目里使用时，Codex 和 Antigravity 都可将完整目录放在该项目的 `.agents/skills/city-film/` 下。[agents/openai.yaml](agents/openai.yaml) 提供 Codex 的显示名称和示例指令，其他工具可忽略。

### 在本机共用一份代码

在 macOS 或 Linux 上，克隆仓库或下载 ZIP 并解压，进入包含 `SKILL.md` 的根目录。

```sh
git clone https://github.com/zonemeen/city-film.git
cd city-film
```

下面以 Antigravity 为例。安装到 Codex 时，将第一行改成 `dest="$HOME/.agents/skills/city-film"`。同时使用两款工具，可以分别运行一次，后续只需更新同一份代码。

```sh
dest="$HOME/.gemini/config/skills/city-film"
if [ -e "$dest" ] || [ -L "$dest" ]; then
  printf '目标已存在，保留原有安装 %s\n' "$dest"
elif [ -f SKILL.md ]; then
  mkdir -p "$(dirname "$dest")" && ln -s "$PWD" "$dest"
else
  printf '请先进入 city-film 项目根目录\n'
fi
```

保留链接指向的原目录，安装后新开会话。可以在输入框键入上表的调用名，看到补全菜单显示 `city-film` 和城市短片说明，就能确认工具已识别技能，无需发送任务。若工具不读取符号链接，直接复制完整目录。远程会话需要把技能文件放到远端工作区，或使用平台提供的技能上传功能。

### 第一次使用

建议先让 Agent 排分镜。下面用 Codex 举例，换到 Antigravity App 时将开头换成 `/city-film` 即可。

```text
$city-film 做一期浙江绍兴的文旅短片，用奉化版的节奏。
让乌篷船、黄酒和本地小吃穿插出现，开头和结尾都回到水乡。
先给我分镜表，标出哪些镜头值得做动态，暂时不生成图片或视频。
```

## 选择画面制作方式

### 底图和封面从哪里来

有指定工具或现成照片时，优先按你的要求处理。需要新图时，Agent 先检查当前会话能否生图、能否传参考图，以及能否保存原图。

| 当前情况 | 处理方式 |
| --- | --- |
| 有内置生图工具 | 优先使用当前可用工具，例如 Codex 的 ImageGen、Antigravity 中可用的 Nano Banana 系列。具体模型、权限及额度取决于本次会话 |
| 工具缺失、额度不足或无法满足参考图要求 | 保留已完成的图片，询问缺少的部分要用已登录的第三方生图网页、本地图片，还是只要完整提示词 |
| 只要提示词 | 每张独立底图给一条可复制的提示词，标明对应镜号。封面按 3:4 单独写。跳过图片生成、视频服务和剪辑 |

在 Antigravity 中，可以直接这样说。

```text
/city-film 用奉化版做一期绍兴。用当前可用的生图工具做底图，
只用图片剪辑，配我提供的音乐，保留双语字幕，另出三张 3:4 封面。
```

### 是否使用图生视频

这一步与图片来源分开选择。准备制作成片时，如果你还没指定，Agent 会先问你有没有可用的图生视频服务。

> 这次有可用的图生视频服务吗？有的话，请粘贴已登录的创作页或项目页普通网址。没有或不想用，回复“只用图片”即可。

**只用图片。** 跳过视频平台的登录、上传和生成。长镜头缓慢推近，速度在镜头两端放缓，单次最多放大 4.5%。不足 0.30 秒的快切和蓝晒线稿保持固定。字幕独立叠加，五套预设都能导出完整配乐版。

```text
$city-film 用我提供的绍兴照片和音乐剪一版，只用本地素材。
长镜头轻轻推近，快切保持静止。缺图时先列出需要补拍的画面。
```

**选用图生视频。** 在浏览器登录你要用的平台，粘贴创作页的普通网址即可。不要发送密码、Cookie 或带登录凭证的链接。若当前 Agent 可以操作已登录的页面，它会核对模型、时长和费用。若无法操作，可拿到运动提示词后自行生成，再提供下载的 MP4。已有本地视频时可直接导入。

```text
我用 Seedance，已登录的创作页是〈在这里粘贴网址〉。
先用乌篷船这张图试一条。船向右缓行，水面泛起涟漪，两岸建筑保持不动。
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
| 选题、排分镜、写提示词 | 能读取技能说明的 Agent |
| 准备无字底图和封面 | 当前会话可用的生图工具、你指定的第三方服务或现成图片 |
| 本地建表、导出提示词 | Python 3.9+ 标准库 |
| 可选的图生视频 | 已登录的服务及可操作的浏览器，或者现成 MP4。全图片版跳过此项 |
| 本地分析、剪辑和导出 | Python 3.9+、FFmpeg、FFprobe。Python 脚本仅用标准库，FFmpeg 需支持 `libx264`、`ass`、`edgedetect`、`drawgrid`，缓推用到 `loop` 和 `perspective` |
| 制作西平式操作演示片头 | macOS、Swift 编译器和 AppKit，仅此步骤需要 |

**不必每张图都生成视频。** 奉化样片用了 37 张独立底图、16 条动态原片，剪成 39 镜。竹筏、撒料和注水适合保留动作，几帧就切走的器物纹理可以静置。不同平台的时长和费用以提交时的界面为准。本地脚本不会上传素材或提交生成任务。

## 只导出提示词

可以先在会话里说「给我绍兴全片的底图提示词，复用的画面合并，另外写三款封面提示词，先不生成图片或视频」。即使没有任何生成服务也能完成这一步。

如果想试试本地导出，仓库自带的[三镜素材表](assets/demo/sources.csv)已填好示例提示词。在仓库根目录运行以下命令，只需 Python。

```sh
python3 scripts/city_film.py prompts assets/demo --out "$HOME/city-film-demo-prompts.md"
```

自己的项目可在建表后，让 Agent 按分镜写好 `sources.csv` 的「生图提示词」列，再运行 `python3 scripts/city_film.py prompts "$P"`。脚本按首次出场顺序整理成 `$P/image-prompts.md`，同一素材只列一次，保留所有复用镜号。已有文件不会被覆盖，可用 `--out` 指定新文件。

## 本地试剪

准备好 Python、FFmpeg 和 FFprobe 后，在项目根目录运行。示例使用随附的[三镜计划](assets/demo/plan.json)和静帧，无需登录、配乐或生成额度。

```sh
OUT="$HOME/Movies/city-film-demo"
python3 scripts/city_film.py render assets/demo --silent --pack --out "$OUT"
python3 scripts/city_film.py verify assets/demo "$OUT"
```

打开 `$OUT/main.mp4` 查看带字版。预期得到 **960 × 540、29 fps、63 帧** 的静音短片，约 2.17 秒。三镜的 `end` 分别是 6、11、63，表示累计结束帧，单镜时长依次为 6、5、52 帧。前两张固定，第三张水蜜桃缓慢推近。再次试剪请更换 `OUT`，脚本会保留已有目录。

若中文字幕显示为方框，将计划里的 `font_zh` 换成本机安装的中文字体，例如思源宋体。默认中英文字体分别为 Songti SC 和 DIN Condensed。

## 制作自己的短片

在独立目录建立项目，避免把个人素材和导出文件混入技能目录。

```sh
P="$HOME/Movies/绍兴-越水人家"
python3 scripts/city_film.py new "$P" --city 绍兴 --title 越水人家 --style fenghua --provider none
```

`--provider` 只选择图生视频方案，底图来源可逐张记录在 `sources.csv` 的「图片来源」列。在交互式终端中省略此参数会显示选择菜单。脚本非交互运行时默认只用图片。可以把示例里的 `none` 换成 `seedance`、`happywan`、`flow`、`other` 或 `local`。若希望图片完全静止，加 `--still-motion hold`。

1. **定节奏。** `new` 创建分镜模板 `plan.json` 和素材表 `sources.csv`。按实际城市填写画面和字幕。沿用已知配乐时可以匹配本地音轨。换曲时先找鼓点和乐句，再分配切镜与镜内动作。
2. **准备素材。** 按计划中的 `asset` 编号将底图放进 `stills/`，混剪时将动态原片导入 `videos/`。旧项目的 `flow/` 仍可用。同一素材可以在不同镜头使用不同帧段。
3. **预览和交付。** 底图齐备后可用 `--draft --silent` 预览缺少动态原片的镜头。正式导出前核对地名、字幕、动势和音乐重拍。中途暂停后沿用原项目继续。

旧项目也能通过 `render --stills-only` 单独导出全图片版，原有计划和原片保持不变。[本地制作指南](references/production.md)包含配乐导入、镜头字段、下载归档、预览、正式导出和复核命令。

| 输出 | 文件 |
| --- | --- |
| 带字成片与无字版 | `main.mp4`、`clean.mp4` |
| 分镜总览与时间表 | `board.jpg`、`timeline.csv`、`export.json` |
| 可编辑字幕 | `captions.srt`、`captions.ass` |
| 加上 `--pack` 导出的静音分镜和剪辑素材包 | `clips/`、`edit.zip` |

完整创作流程还可单独生成三款手机封面和简短发布文案。详见[底图、缓推与图生视频](references/visuals.md) · [模型选择片头](references/intro.md) · [封面与发布](references/covers.md)。

## 素材与发布

项目附带三张示例帧和预设时间表，配乐和参考视频按需自备。AI 画面可能与实际地标、菜品和季节有差异。发布前请复核事实和素材授权，按平台要求标注 AI 创作。分享 `edit.zip` 前请检查原片、音乐和素材表的可分发范围。
