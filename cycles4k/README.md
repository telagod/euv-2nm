# W17 · 一片晶圆的曝光之旅

[播放全片](NXE-Cycles-4K.mp4)　[手机轻量版](preview/Watch.mp4)　[离线逐帧查看](index.html)　[镜头一览](Overview.jpg)　[机内近看](Interior-4K.mp4)　[模型、计算和验证](VALIDATION.md)

整片 3 分 24 秒，3840 × 2160，24 fps，H.264、BT.709、无声。可直接播放 MP4。手机轻量版由完成后的 4K 主片缩小到 1280 × 720，保留全部章节。电脑浏览器打开 `index.html` 可跳转 23 章、逐帧检查交接和慢放。另附[锡靶与等离子体](Source-4K.mp4)和[晶圆曝光](Exposure-4K.mp4)两段可独立播放的慢镜。

跟随金色边标 **W17**。蓝色边标的 W16 在另一台上并行曝光。[首场的最后一个开光整帧](preview/W17-01.jpg)与[第 61 场完成](preview/W17-61.jpg)均为 4K，取自拍摄工程第 2,076 和 2,832 帧。画面右下方的计数只包含已完成的场，左上角机型后的数字为整机镜头序号。蓝紫到青绿的色带表示 61 个完整场的写入次序。掩模在批次准备阶段就位，入口与出口都连接外部涂胶显影轨道。片中彩色光路、狭缝、潜像和微观图窗用于解释不可见或难以直接观察的物理量。显影、刻蚀和成品芯片制造均不在镜头范围内。

复制时保留完整的 `cycles4k/` 目录和相对路径。在该目录执行 `sha256sum --check --quiet SHA256SUMS` 可以逐文件校验。完整重建仅需 [重建脚本](rebuild.sh)、[渲染脚本](render.sh)、[合成脚本](finish.sh)、[动画源码](src/)、[装配源码](models/assembly/src/)、[慢镜源码](models/slowmotion/src/)、[等离子体源码](models/plasma4k/src/)和[锡光谱输入](models/plasma4k/tanaka_spectrum.csv)。[静态装配依据](models/assembly/VALIDATION.md)与[管口距离实验](models/assembly/SOURCE.md)可单独查阅。

## 在 Blender 中查看

[剪辑界面](preview/Timeline.png)　[整机界面](preview/Machine.png)　[机内近景界面](preview/Interior.png)

建议用制作时的 Blender 4.2.23 LTS 或兼容的新版。较旧的 4.0.2 读入测试工程时会报告版本警告，避免用它覆盖保存。本机项目根目录另备 `bash Open-Cycles.sh`，用项目内的 4.2.23 打开剪辑。加参数 `Machine` 或 `Interior` 可直达整机或机内近景。此启动脚本和 Linux 便携运行环境仅留在制作机器上。初次打开整机或近景时用实体视图，方便旋转和拆看。带材质和完整光照的 4K 实渲请看成片。

- [Timeline.blend](Timeline.blend) 与完整 MP4 放在同一目录，保留 `reels/`。鼠标放在预览或时间线上，用空格播放和暂停。拖动时间尺可跳转。频道 2 为成片，频道 1 为整组静音的 23 段原生场景条。要看原生镜头，在左侧取消勾选「2 全片」，勾选「1 原生镜头」。字幕、剖视擦除和同步小窗在输出时合成，原生场景条显示干净机位。
- [整机原生镜头](reels/Machine.blend) 可单独打开。底部时间尺标出 17 个工序位置，完整的 34 个镜头名及帧号可在文本编辑器中选择“00 · 播放与剪辑”查看。小键盘 0 退出或进入机位，中键旋转，滚轮缩放。要看剖面，跳至第 281 帧。第 792 帧看气闸，1,160 帧看测高，1,593 帧看供锡，1,901 帧看集光，2,148 帧看同步扫描。用大纲视图逐组查看，改动前另存一份。
- [Scanner.blend](Scanner.blend) 保存原始动作时钟的 3,264 帧。整机拍摄版把开场扩展到 13 秒，拍摄版第 313 帧之后与原始动作相差 192 帧。两者都含动画。完整影片按下表另外插入微观镜头，回看同一次事件。
- 场景集合 40–48 包含运动控制与光线，47 控制数字剖切。49–56 呈现操作台、机械臂与真空和光机细节。57–59、65–68 包含出射筒、镜架、测量头、阀组、轨道、集光内衬、热管理及气闸观察盖。第 804 帧看完整气闸，第 857 帧看剖面。盖板随镜头数字剖切，实际工序中仅两侧狭缝门运动。整机 1 BU = 1 m。微观镜头各自使用毫米或微米单位，观察窗标注另见成片。
- [base.blend](base.blend) 是静态装配，[九张视图](preview/static/)可直接查看。`models/` 提供几何、求解与对照输入。主片七个 Cycles 场景和一份机内近景工程在 [reels](reels/) 中，按项目整体保留相对路径。

## 机内近看

[27 秒机内近景](Interior-4K.mp4)另设微距机位，九个镜头各 3 秒，没有字幕遮挡。[打开近景动画](reels/Interior.blend)可用空格播放。时间轴标记对应下表，近景沿用主机运动并单独调整观看速度。[九段预览](preview/interior.jpg)和[逐帧校验](interior.json)可用来对照。

| 近景时间 | 查看部位 | 对应 Machine 帧 |
|---|---|---:|
| 00:00 | 进片、晶圆边缘与预对准 | 436–502 |
| 00:03 | 肩关节、肘关节和腕部联动 | 578–671 |
| 00:06 | 叉片退出、外门下落，两侧小窗内露出推杆 | 736–766 |
| 00:09 | 顶针托片、落座和撤回 | 1081–1128 |
| 00:12 | 三个测高通道按片边位置分别启停 | 1134–1201 |
| 00:15 | 两个工作台交错换位 | 1322–1414 |
| 00:18 | 从等离子体到集光镜 | 1849–1920 |
| 00:21 | 照明级反射镜与背部支承 | 1921–1992 |
| 00:24 | 通过出射筒下方的间隙看狭缝扫描 | 2115–2279 |

各段按动作需要重新分配观看时间。紫色光路、红色测高光和有色图案为伪彩，视窗和传感器为演示结构。第 3 段保留透明盖板，第 9 段保留出射筒，可以看到实际几何中的门板和狭缝。

**双机位逐帧。** 打开 [index.html](index.html)，展开“机内近看”，在任一照片下点“双机位逐帧”。用滑块、左右方向键或前后帧按钮，看主片和机内镜头中同一动作的不同角度。左侧或上方为主片，另一面为对应的 72 帧近景。每侧显示影片内的帧号和各自的演示时钟。近景用到子帧，主片取最接近的整数帧。集光、照明两段改用相对发光时刻的纳秒计时。建议先看气闸门的小窗、双台交错和出射筒下方。

下列九张为独立机位拍摄的 4K Cycles 检视图。在离线网页底部展开“机内近看”，点击照片打开原尺寸。点“定位主片”可以看照片时刻的整机动作。括号中为 `Machine.blend` 的动作帧号，机位和布光见 [拍摄脚本](src/inspection.py) 和 [坐标表](src/shots.py)。

| 上下料与隔离 | 运动与测量 | 光源与投影 |
|---|---|---|
| [预对准与导轨（484）](inspection/A-Track.jpg) | [顶针与吸附盘（999）](inspection/D-Chuck.jpg) | [集光与供接锡（1593）](inspection/G-Source.jpg) |
| [大气机械臂（738）](inspection/B-Robot.jpg) | [测高探头（1166）](inspection/E-Probe.jpg) | [照明镜架（1441）](inspection/H-Relay.jpg) |
| [气闸执行器（804）](inspection/C-Valve.jpg) | [双台换位（1364）](inspection/F-Exchange.jpg) | [出射筒与末级镜架（1441）](inspection/I-Projection.jpg) |

## 时间码

| 起始 | 工序 | 场景与本地帧 |
|---|---|---|
| 00:00 | 洁净室、控制台与整机剖视 | [Machine](reels/Machine.blend) 1–312 |
| 00:13 | 批次准备与掩模就位 | [Machine](reels/Machine.blend) 313–408 |
| 00:17 | 进片、预对准与大气传片 | [Machine](reels/Machine.blend) 409–672 |
| 00:28 | 外门闭合、抽气均压 | [Machine](reels/Machine.blend) 673–843 |
| 00:35.125 | 真空交接、顶针与静电夹持 | [Machine](reels/Machine.blend) 844–1128 |
| 00:47 | 测高、对准与双台并行 | [Machine](reels/Machine.blend) 1129–1320 |
| 00:55 | 双台换位与首场定位 | [Machine](reels/Machine.blend) 1321–1464 |
| 01:01 | 驱动光传输、供锡与接锡 | [Machine](reels/Machine.blend) 1465–1632 |
| 01:08 | 预脉冲、液膜和边缘飞散 | [Tin](reels/Tin.blend) 1–312 |
| 01:21 | 主脉冲加热锡靶 | [Plasma](reels/Plasma.blend) 1–144 |
| 01:27 | 温度、速度、电荷与光谱 | [Plasma](reels/Plasma.blend) 145–360 |
| 01:36 | 膨胀、复合与冷却 | [Plasma](reels/Plasma.blend) 361–480 |
| 01:41 | 回看一次发光、集光与投影 | [Machine](reels/Machine.blend) 1849–2064 |
| 01:50 | 首场完成、第二场同步和步进 | [Machine](reels/Machine.blend) 2065–2352 |
| 02:02 | 第三场中心的剂量累积 | [Machine](reels/Machine.blend) 2353–2544 |
| 02:10 | 单场回看与曝光窗口 | [Field](reels/Field.blend) 1–240 |
| 02:20 | 反射掩模剖面 | [Mask](reels/Mask.blend) 1–144 |
| 02:26 | 空中像与离焦对照 | [Focus](reels/Focus.blend) 1–120 |
| 02:31 | 光刻胶吸收与潜像 | [Resist](reels/Resist.blend) 1–360 |
| 02:46 | 回到整片、逐场写入 | [Machine](reels/Machine.blend) 2545–2832 |
| 02:58 | 双台回程、解吸取片 | [Machine](reels/Machine.blend) 2833–3024 |
| 03:06 | 返回气闸、隔离复压 | [Machine](reels/Machine.blend) 3025–3252 |
| 03:15.5 | 接回晶圆、送回轨道 | [Machine](reels/Machine.blend) 3253–3456 |

## 复算与重渲

实测环境为 Linux x86-64、[Blender 4.2.23 LTS](https://download.blender.org/release/Blender4.2/)、RTX 4060 Laptop 8 GB、OptiX、Open Image Denoise、Python 3.12、NumPy、SciPy、Pillow、OpenCV、FFmpeg 和 ffprobe 6.1、G++ 13。中文用 Noto Sans CJK SC Regular / Bold，数字用 DejaVu Sans Mono。可选的字幕覆盖测试另用 fontTools。复现交付版的 Blender 窗口排布会用到 `xvfb-run` 和 `xauth`。只看影片或打开现有工程无需这些工具，无插件或网络资产需求。

先复制工程，在**副本**中执行。构建和编码会覆盖副本的同名输出。下例中的 Blender 路径替换为本机安装位置。原始帧约占 140 GB，建议为帧及计算中间量留 170 GB 可用空间。

```bash
export BLENDER=/absolute/path/to/blender
export DEVICE=OPTIX
bash finish.sh check
bash rebuild.sh verify
```

上面两条检查现有文件。重新生成与实渲时，使用以下命令。短片检查可直接从 `render.sh` 开始。

```bash
bash rebuild.sh all
python3 src/typecheck.py
bash render.sh draft "$PWD/.draft"
python3 src/compose.py --draft .draft Draft.mp4
python3 src/compose.py --draft --interior .draft Interior-Draft.mp4
bash render.sh full "$PWD/.plates"
"$BLENDER" -b --factory-startup -t 4 --python-exit-code 1 reels/Machine.blend \
  -P src/inspection.py -- inspection 3840
bash finish.sh "$PWD/.plates" fit
```

最后一行的 `fit` 让 Blender 在独立虚拟窗口内保存剪辑、整机与近景的预览布局，显示完整时间尺，收起大纲里的零件。如果计算环境只支持后台渲染，可省略 `fit`。此时打开重建工程后，在视频预览区和时间线各按一次 Home，可以显示完整画幅和全部章节。

若要与交付版比对，在保留的交付副本里执行以下两条命令。最后的参数是执行过 `bash rebuild.sh all` 的独立目录。第一条比对场景和数值结果，第二条在同一 CPU 上重拍两组小样并比较图像。

```bash
"$BLENDER" -b --factory-startup -t 4 --python-exit-code 1 -P src/compare.py -- /path/to/rebuilt
python3 src/retakes.py /path/to/rebuilt
```

有可用的渲染设备时，也可运行 `python3 src/retakes.py --originals /path/to/rebuilt`，用 4K 正式拍摄的采样设置重拍八张原始底片并与 `camera/` 比对。只检查当前工程的八个机位可把最后一个参数改成 `.`。

仅重渲一帧可用下面的命令。没有 OptiX 时可设 `DEVICE=CPU`，运行时间会相应增加。

```bash
"$BLENDER" -b --factory-startup -t 4 --python-exit-code 1 reels/Machine.blend \
  -P src/trace.py -- "$PWD/.still" 1593
```

[主片清单](NXE-Cycles-4K.csv)和[机内近景清单](Interior-4K.csv)按合成顺序记录每张底片的机位、帧号、Cycles 采样上限、时长、SHA-256 和拍摄注记。第三场拉近及拉远的 97 帧带有 126° 快门注记，精确设置由 [trace.py](src/trace.py) 在拍摄时启用。[camera](camera/) 保留每个原生场景的一张原始 PNG，方便核查干净画面与元数据。其余原始帧、缓存、编译产物和渲染软件均不在工程目录内。
