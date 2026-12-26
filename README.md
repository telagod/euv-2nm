# W17 · 一片晶圆的曝光之旅

[**观看影片**](https://telagod.github.io/euv-2nm/)　·　[下载 4K 原片](https://github.com/telagod/euv-2nm/releases/latest/download/NXE-Cycles-4K.mp4)　·　[下载完整 Blender 工程](https://github.com/telagod/euv-2nm/releases/latest/download/NXE-Cycles-4K.zip)　·　[全部资源](https://github.com/telagod/euv-2nm/releases/latest)

跟着带金色边标的 W17 进入曝光机。从传片、测高到双台换位，镜头跟随同一片晶圆，途中放慢一次锡滴受激、等离子体发光与光刻胶吸收的过程。全片 **03:24**，Blender Cycles 渲染，4K UHD、24 fps、无声。另有 [27 秒机内近景](https://github.com/telagod/euv-2nm/releases/latest/download/Interior-4K.mp4)、[光源慢镜](https://github.com/telagod/euv-2nm/releases/latest/download/Source-4K.mp4)和[曝光慢镜](https://github.com/telagod/euv-2nm/releases/latest/download/Exposure-4K.mp4)。

[![整机剖视，点击播放](cycles4k/preview/02-0282.jpg)](https://telagod.github.io/euv-2nm/)

参考 ASML TWINSCAN NXE:3800E，基于公开资料的独立研究模型。2 nm 指逻辑工艺节点，曝光波长为 13.5 nm，数值孔径为 0.33。光路使用伪彩，未公开的设备尺寸和微观过程采用建模假设。详见[计算与检测](cycles4k/VALIDATION.md)。

## 下载与打开

**浏览源码**可直接克隆仓库。网页源文件位于 [docs](docs/)，主片和机内片使用 1080p 播放副本。

**播放、拆看或编辑**请从 Releases 下载 `NXE-Cycles-4K.zip`，解压后保留目录结构。GitHub 自动生成的 Source code 压缩包仅包含仓库文件。下方工程说明中的本地模型、原片和拍摄底片路径以完整包为准。

| 打开文件 | 使用方式 |
| --- | --- |
| `cycles4k/index.html` | 离线播放、23 章跳转、九组双机位逐帧对照 |
| `cycles4k/Timeline.blend` | 用 Blender 4.2 LTS 打开，空格播放，拖动时间尺定位 |
| `cycles4k/reels/Machine.blend` | 查看和拆解整机动画 |
| `cycles4k/reels/Interior.blend` | 查看九段近景动作 |
| `cycles4k/base.blend` | 静态装配与九个观察场景 |

Linux 在解压目录运行 `bash Open-Cycles.sh` 打开剪辑，加参数 `Machine` 或 `Interior` 可打开对应机位。如 Blender 未加入 PATH，请设定 `BLENDER` 为可执行文件路径。工程包不含 Blender 安装程序。

## 工程与源码

- `cycles4k/` 是可独立复制的完整工程。请保留目录结构，剪辑引用同目录中的成片和机位。进入该目录执行 `sha256sum --check --quiet SHA256SUMS` 可核验全部文件。
- [动画与渲染](cycles4k/src/)　[静态装配](cycles4k/models/assembly/src/)　[微观慢镜](cycles4k/models/slowmotion/src/)　[等离子体求解](cycles4k/models/plasma4k/src/)
- [重建、重渲与验收](cycles4k/README.md#复算与重渲)请在副本上执行。静态装配与动画源码均可独立检查。复现实测环境使用 Blender 4.2.23 LTS。

## 静态模型

**用 Blender 打开 `cycles4k/base.blend`**，默认显示整机。全部零件、光线、文字和材质都在文件内，不需要插件、贴图或联网。设备服务于 2 nm 逻辑节点，曝光波长 13.5 nm，NA 0.33，标称分辨率 13 nm。外观按公开图像定标，未公开的机械布局、光学面和运动参数采用示意假设。不可作为制造、安装或性能验收依据。

**光源优化**　先打开 [管口距离与遮挡交互图](https://telagod.github.io/euv-2nm/collector.html)，比较 27、280 和 300 mm 三档，再到场景 06 观察空心喷嘴、锡滴和接收锥。两端各退到离等离子体 300 mm 后，原 88 条被挡射线均通过。此距离是模型选择。[计算和限制](cycles4k/models/assembly/SOURCE.md)记录了光束余量、重力补偿与失配对照。

[静态建模依据](cycles4k/models/assembly/VALIDATION.md)　[装配接口](cycles4k/models/assembly/REVIEW.md)　[几何检查](cycles4k/base.json)

原尺寸静态图位于完整包的 `cycles4k/preview/static/` 目录。

## 查看和拆解

在 Blender 右上角的**场景下拉框**切换视角。每个场景有独立相机，点击下表编号可直接看对应的 Cycles 渲染。

| 场景 | 观察重点 |
|---|---|
| [01 整机](docs/media/views/01.webp) | 左侧双端口、操作屏、分阶检修门和洁净室。主机外罩约 10.30 × 3.20 × 3.40 m。 |
| [02 拆壳](docs/media/views/02.webp) | 从左向右查看装载、测量与曝光、光源和配套。外罩、腔体前盖与光源前半壳已移开。 |
| [03 光路](docs/media/views/03.webp) | 从右下锡等离子体出发，经集光镜、中间焦点、四片照明镜、掩模及六片投影镜，终点为 A 台。 |
| [04 晶圆](docs/media/views/04.webp) | 左侧 B 台测量、右侧 A 台曝光。青色双向弧线表示两台的换位轨迹。 |
| [05 传片](docs/media/views/05.webp) | 气闸、真空机械臂与测量端。图示为分步动作的合成，实际开关阀时序未模拟。 |
| [06 集光](docs/media/views/06.webp) | 左侧为接收锥，右侧为供锡端，金色点列表示放大后的锡滴。 |
| [07 厂务](docs/media/views/07.webp) | 看楼下激光输出接口、剖开的传输管和楼板贯通处。只画了靠近扫描机的末段。 |
| [08 掩模](docs/media/views/08.webp) | 从下向上看反射面、对准标记、夹具及入射和反射束。 |
| [09 检修](docs/media/views/09.webp) | 移去外罩，保留主要舱盖，便于和 02 对照。 |

- 鼠标中键拖动旋转，Shift 加中键平移，滚轮缩放。选中零件后按小键盘句点聚焦，按小键盘 `/` 隔离，再按一次恢复。小键盘 `0` 返回当前场景相机。无小键盘时使用“视图”菜单下的相机、局部视图和框选查看功能。
- 从上方或下方看时，在大纲视图关闭 `80 洁净室` 和 `81 厂务层` 的眼睛。01 中关闭集合 01、02 去掉外皮，关闭 11、16 露出光源和光学舱。需要 F12 渲染也隐藏时，取消相应集合前的勾选。
- 紫色表示 EUV，红色表示 CO₂ 驱动光或测量头的测量束，青色表示晶圆中心路线。60 至 64 为可关闭的示意层。束宽、发光点、锡滴、片上色块及掩模图样为辨认而放大或简化。全局使用米制，1 Blender 单位等于 1 m。
- 场景共享同一批零件，修改会同步到其他场景。需要制作独立版本时先另存副本。重复件还共享网格，单改网格前可在对象数据属性中点击用户数量使其独立。

## 单独重渲静态视图

在项目根目录执行以下命令可用 CPU 预览光路，图片写入 `cycles4k/.work/03.png`。

```bash
"${BLENDER:-blender}" -b --factory-startup cycles4k/base.blend --python-exit-code 1 \
  -P cycles4k/models/assembly/src/render.py -- 03 --draft
```

删去 `--draft` 会覆盖 `cycles4k/preview/static/` 中的对应成图。省略编号可渲染九个场景。支持 CUDA 的机器可在末尾加 `--cuda`。
