# Blender Code Dioramas — 16 个纯 Python 代码生成的 3D 微缩景观

> **🌐 在线 360° 可拖动 3D 展厅（含 Cycles 光追烘焙 & 动图切换）：[https://jiayang-buaa.github.io/blender-code-dioramas/](https://jiayang-buaa.github.io/blender-code-dioramas/)**
>
> **100% Pure-Code Procedural 3D Dioramas in Blender 5.2 + Python (`bpy` / `bmesh` / Cycles / Pillow)**  
> 零外部 3D 模型、零下载贴图、零 HDRI、零手动 GUI 捏模——从 `--factory-startup` 空白场景出发，全部几何建模、材质节点、中文招牌贴图、灯光与动态镜头均由纯 Python 脚本生成。

## 16 场景总览（Gallery）

| | | | |
| :---: | :---: | :---: | :---: |
| ![01](previews/01_popup_book.jpg)<br>[**01 摊开立体书 · 悬崖树屋图书馆**](scenes/01_popup_book) | ![02](previews/02_suitcase_amalfi.jpg)<br>[**02 复古皮箱 · 地中海悬崖山城**](scenes/02_suitcase_amalfi) | ![03](previews/03_vertical_metro.jpg)<br>[**03 双层剖面 · 山城轻轨与地铁**](scenes/03_vertical_metro) | ![04](previews/04_iceberg_aurora.jpg)<br>[**04 倒锥冰山 · 极光科考站**](scenes/04_iceberg_aurora) |
| ![05](previews/05_cloud_viaduct.jpg)<br>[**05 悬跨镂空 · 云海蒸汽石拱桥**](scenes/05_cloud_viaduct) | ![06](previews/06_tree_bakery.jpg)<br>[**06 螺旋树干 · 百年巨树面包房**](scenes/06_tree_bakery) | ![07](previews/07_sakura_crossing.jpg)<br>[**07 樱花铁道平交道与电车**](scenes/07_sakura_crossing) | ![08](previews/08_ginkgo_bookstore.jpg)<br>[**08 穿楼银杏的秋日书屋**](scenes/08_ginkgo_bookstore) |
| ![09](previews/09_jiangnan_teahouse.jpg)<br>[**09 江南烟雨石拱桥与茶肆**](scenes/09_jiangnan_teahouse) | ![10](previews/10_cliff_lighthouse.jpg)<br>[**10 礁石切面上的海崖灯塔**](scenes/10_cliff_lighthouse) | ![11](previews/11_clocktower_tram.jpg)<br>[**11 黄昏欧式钟楼与有轨电车**](scenes/11_clocktower_tram) | ![12](previews/12_rainy_konbini.jpg)<br>[**12 雨夜高架桥下的便利店**](scenes/12_rainy_konbini) |
| ![13](previews/13_darkroom_loft.jpg)<br>[**13 斜顶阁楼摄影暗房与桌搭**](scenes/13_darkroom_loft) | ![14](previews/14_snow_onsen.jpg)<br>[**14 雪夜温泉旅馆与竹林风吕**](scenes/14_snow_onsen) | ![15](previews/15_steampunk_dome.jpg)<br>[**15 蒸汽朋克浮空温室与飞艇**](scenes/15_steampunk_dome) | ![16](previews/16_deepsea_dome.jpg)<br>[**16 深海玻璃穹顶观测站**](scenes/16_deepsea_dome) |

---

## 成品直接下载（GitHub Releases）

如果你只想直接打开 `.blend` 模型或在手机上保存实况 Live 图，无需自己重新渲染，可直接前往 [**Releases**](https://github.com/JiaYang-BUAA/blender-code-dioramas/releases) 下载：

- `dioramas-16-blend-packed.zip` — 全部 16 个已打包好贴图的 `.blend` 工程文件（约 40 MB）
- `dioramas-16-android-livephotos.zip` — 全部 16 张 `3:4` 竖屏安卓实况图（`MVIMG_*.jpg`，约 53 MB，支持小米/OPPO/vivo/华为/三星相册及小红书实况图；请以**原文件**拷贝到手机 `DCIM/Camera/`）

---

## 快速复现（Quickstart）

### 1. 环境要求
- **Blender 5.2 LTS**（或其他兼容 Blender 5.x Cycles API 的版本，需加入 `PATH` 或通过 `--blender` 指定）
- **Python 3.10+** + **Pillow**（用于程序化绘制中文招牌、书页、海报、贴纸等 2D 贴图）
- **FFmpeg**（仅当需要运行 `tools/` 封装动画或安卓 Live 图时需要）

```bash
git clone https://github.com/JiaYang-BUAA/blender-code-dioramas.git
cd blender-code-dioramas
pip install -r requirements.txt
```

### 2. 一键构建并渲染任意场景

```bash
# 查看全部 16 个场景编号
python run_scene.py --list

# 草稿预览模式（1024×1024 @ 48 samples，构建 .blend + 渲染视图）
python run_scene.py 01 --mode draft

# 成图高清模式（1920×1920 @ 128 samples）
python run_scene.py 01 --mode final

# 仅生成 2D 程序化贴图（不启动 Blender）
python run_scene.py 01 --textures-only

# 指定 Blender 路径与 CPU 线程数（防风扇满载）
python run_scene.py 08 --mode draft --threads 4 --blender "D:/blender/blender.exe"
```

也可以进入单个场景目录手动两步执行（由于 Blender 自带 Python 通常不包含 `Pillow`，先用系统 Python 生成贴图，再交给 Blender 建模渲染）：

```bash
cd scenes/01_popup_book
python generate_textures.py
blender -b --factory-startup --python build_scene.py -- --mode draft
```

### 3. 跨平台字体说明（Windows / macOS / Linux）
脚本默认按 Windows 系统字体（如 `msyhbd.ttc`、`georgiab.ttf`）编写，仓库内置了 [`common/font_fallback.py`](common/font_fallback.py) 透明字体回退层：在 macOS 与 Linux 下会自动回退到 PingFang / Hiragino / Noto Sans CJK / DejaVu 等系统字体。如需自定义中英文字体，可设置环境变量：

```bash
export DIORAMA_FONT_ZH="/path/to/NotoSansCJK-Bold.ttc"
export DIORAMA_FONT_LATIN="/path/to/Georgia-Bold.ttf"
```

---

## 目录结构与技术原理

```text
blender-code-dioramas/
├── run_scene.py               # 16 场景统一命令行入口
├── common/
│   └── font_fallback.py       # Pillow 跨平台中英文字体回退
├── previews/                  # 16 张高清成图压缩预览（README 展示用）
├── scenes/                    # 16 个独立微缩场景源码（共 99 个 .py 文件）
│   ├── 01_popup_book/         #   generate_textures.py + materials.py + 几何模块 + build_scene.py
│   ├── ...
│   └── 16_deepsea_dome/
└── tools/                     # 动态渲染与封装工具
    ├── animate_season1.py     #   Season 1（4 场景）动图序列帧渲染脚本
    ├── animate_season2.py     #   Season 2（6 场景）动图序列帧渲染脚本
    ├── animate_season3.py     #   Season 3（6 创新结构场景）原生 3:4 动图渲染脚本
    └── make_android_livephotos.py  # 封装 Motion Photo V2 + MicroVideo V1 双兼容安卓实况图
```

### 16 场景清单

| 编号 | 目录 | 中文主题 | English Title | 结构形式 |
| :---: | :--- | :--- | :--- | :--- |
| 01 | [`scenes/01_popup_book`](scenes/01_popup_book) | 摊开立体书 · 悬崖树屋与浮空图书馆 | Pop-Up Book Library & Cliff Treehouse | 145° 摊开立体书 |
| 02 | [`scenes/02_suitcase_amalfi`](scenes/02_suitcase_amalfi) | 复古皮箱 · 地中海海岸悬崖山城 | Vintage Suitcase Amalfi Coast | 98° 开合行李箱 |
| 03 | [`scenes/03_vertical_metro`](scenes/03_vertical_metro) | 双层剖面 · 山城穿楼轻轨与地下地铁站 | Vertical Metro City & Underground | 1.76:1 纵深双层剖面 |
| 04 | [`scenes/04_iceberg_aurora`](scenes/04_iceberg_aurora) | 倒锥冰山 · 极光科考站与冰下蓝鲸 | Inverted Iceberg Aurora Station | 水上 1 : 水下 2 倒锥冰山 |
| 05 | [`scenes/05_cloud_viaduct`](scenes/05_cloud_viaduct) | 悬跨镂空 · 云海峡谷蒸汽火车石拱桥 | Cloud Canyon Steam Viaduct | 双崖镂空三拱桥 |
| 06 | [`scenes/06_tree_bakery`](scenes/06_tree_bakery) | 螺旋树干 · 百年巨树三层森林面包房 | Spiral Hollow-Tree Forest Bakery | 有机巨树螺旋剖面 |
| 07 | [`scenes/07_sakura_crossing`](scenes/07_sakura_crossing) | 樱花铁道平交道与复古电车 | Sakura Railway Crossing & Tram | 季节铁道街景 |
| 08 | [`scenes/08_ginkgo_bookstore`](scenes/08_ginkgo_bookstore) | 穿楼银杏的秋日街角书屋 | Autumn Ginkgo Corner Bookstore | 穿楼生态街角 |
| 09 | [`scenes/09_jiangnan_teahouse`](scenes/09_jiangnan_teahouse) | 江南烟雨石拱桥与临水茶肆 | Misty Jiangnan Canal & Teahouse | 江南水乡拱桥 |
| 10 | [`scenes/10_cliff_lighthouse`](scenes/10_cliff_lighthouse) | 礁石切面上的海崖灯塔与天文屋 | Cliffside Lighthouse & Observatory | 海岸礁石切面 |
| 11 | [`scenes/11_clocktower_tram`](scenes/11_clocktower_tram) | 黄昏欧式钟楼与复古有轨电车 | Dusk European Clocktower & Tram | 欧式街角钟楼 |
| 12 | [`scenes/12_rainy_konbini`](scenes/12_rainy_konbini) | 雨夜高架桥下的 24 小时便利店 | Rainy Night Underpass Konbini | 雨夜高架街角 |
| 13 | [`scenes/13_darkroom_loft`](scenes/13_darkroom_loft) | 斜顶阁楼里的摄影暗房与桌搭 | Attic Photo Darkroom & Desk Loft | 双区室内剖面 |
| 14 | [`scenes/14_snow_onsen`](scenes/14_snow_onsen) | 雪夜温泉旅馆与竹林风吕 | Snowy Night Onsen Ryokan | 雪夜露天风吕 |
| 15 | [`scenes/15_steampunk_dome`](scenes/15_steampunk_dome) | 蒸汽朋克浮空温室与黄铜飞艇 | Steampunk Floating Conservatory | 浮空浮岛飞艇 |
| 16 | [`scenes/16_deepsea_dome`](scenes/16_deepsea_dome) | 深海玻璃穹顶观测站 | Deep-Sea Glass Observatory Dome | 深海海床穹顶 |

---

## 动画与安卓 Live 图生成（Tools）

先构建出各场景对应的 `.blend` 文件，再用 `tools/animate_season*.py` 渲染 PNG 序列帧（示例）：

```bash
# 渲染 Season 3 单个场景原生 3:4 动画帧（默认输出到 output/）
blender -b --factory-startup --python tools/animate_season3.py -- --scene 12_book --out output/frames_s3_3x4

# 将 16 个场景的序列帧打包为安卓单文件实况图（MVIMG_*.jpg）
python tools/make_android_livephotos.py
```

---

## 开源协议（License）

本项目采用 [MIT License](LICENSE) 开源，欢迎学习、修改、二次创作及分享，保留署名即可。
