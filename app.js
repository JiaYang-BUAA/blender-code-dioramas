import { DioramaViewer3D, getModelsMeta } from './viewer3d.js?v=6';

const REPO_URL = "https://github.com/JiaYang-BUAA/blender-code-dioramas";

const DIORAMAS = [
  {
    id: "01",
    slug: "01_popup_book",
    title: "摊开立体书 · 悬崖树屋与浮空图书馆",
    en: "Pop-Up Book Library & Cliff Treehouse",
    category: "structural",
    season: "第三季 · 创新结构",
    struct: "145° 摊开立体书",
    motion: "折纸鸟群盘旋飞舞 · 魔法光点浮升 · 书脊溪流微光",
    detail: "以 145° 摊开的烫金古籍为基座，左页生长悬崖木屋与螺旋阶梯，右页矗立圆顶浮空图书馆，书脊化作落水溪谷与红色书签丝带。",
    files: "6 个 .py",
    spec: "3:4 · 30fps · 3.5s"
  },
  {
    id: "02",
    slug: "02_suitcase_amalfi",
    title: "复古皮箱 · 地中海海岸悬崖山城",
    en: "Vintage Suitcase Amalfi Coast",
    category: "structural",
    season: "第三季 · 创新结构",
    struct: "98° 开合行李箱",
    motion: "地中海海面微波起伏 · 港口渔船轻晃 · 彩灯暖光呼吸",
    detail: "98° 掀开的棕革黄铜锁扣旅行箱内，依势层叠出阿马尔菲彩房、柠檬海岸冰淇淋店、拱顶教堂、沙滩遮阳伞与透明海湾。",
    files: "6 个 .py",
    spec: "3:4 · 30fps · 3.5s"
  },
  {
    id: "03",
    slug: "03_vertical_metro",
    title: "双层剖面 · 山城穿楼轻轨与地下地铁站",
    en: "Vertical Metro City & Underground",
    category: "structural",
    season: "第三季 · 创新结构",
    struct: "1.76:1 纵深双层",
    motion: "高架穿楼轻轨驶过 · 地下站台地铁进站 · 霓虹招牌微闪",
    detail: "打破常规方形底座，以狭长纵深切面同时呈现山城老街、穿楼单轨列车与地下负一层地铁站台及换乘扶梯。",
    files: "6 个 .py",
    spec: "3:4 · 30fps · 3.5s"
  },
  {
    id: "04",
    slug: "04_iceberg_aurora",
    title: "倒锥冰山 · 极光科考站与冰下蓝鲸",
    en: "Inverted Iceberg Aurora Station",
    category: "structural",
    season: "第三季 · 创新结构",
    struct: "水上 1 : 水下 2 倒锥",
    motion: "极光幕帘流光涌动 · 冰下蓝鲸与企鹅巡游 · 风速仪旋转",
    detail: "倒立冰川轮廓呈现冰面之上的暖光极地科考站、雪地车与穹顶帐篷，以及水面之下 2 倍体积的半透明冰山与深海生物。",
    files: "6 个 .py",
    spec: "3:4 · 30fps · 3.5s"
  },
  {
    id: "05",
    slug: "05_cloud_viaduct",
    title: "悬跨镂空 · 云海峡谷蒸汽火车石拱桥",
    en: "Cloud Canyon Steam Viaduct",
    category: "structural",
    season: "第三季 · 创新结构",
    struct: "双崖镂空三拱桥",
    motion: "蒸汽机车冒烟穿桥 · 峡谷云海缓慢飘移 · 悬崖飞瀑流淌",
    detail: "左右双崖峭壁与中央三孔石拱高架桥构成全镂空跨谷结构，红黑涂装蒸汽火车正驶出隧道奔向悬空信号站。",
    files: "6 个 .py",
    spec: "3:4 · 30fps · 3.5s"
  },
  {
    id: "06",
    slug: "06_tree_bakery",
    title: "螺旋树干 · 百年巨树三层森林面包房",
    en: "Spiral Hollow-Tree Forest Bakery",
    category: "structural",
    season: "第三季 · 创新结构",
    struct: "有机巨树剖面",
    motion: "烟囱白烟袅袅升起 · 吊桥灯笼轻摆 · 森林萤火虫漫游",
    detail: "盘根错节的巨树自然剖开三层室内空间——底层砖砌面包烤炉、中层咖啡阁与吊桥露台、顶层树洞书房与卧室。",
    files: "7 个 .py",
    spec: "3:4 · 30fps · 3.5s"
  },
  {
    id: "07",
    slug: "07_sakura_crossing",
    title: "樱花铁道平交道与复古电车",
    en: "Sakura Railway Crossing & Tram",
    category: "street",
    season: "第二季 · 四季街景",
    struct: "铁道街角微缩",
    motion: "复古绿电车穿行铁道 · 樱花花瓣纷飞 · 警示灯交替闪烁",
    detail: "盛放垂樱掩映下的日式铁道平交道，配有红白栏杆、木质候车亭、自动贩卖机与满载春光的双节复古电车。",
    files: "7 个 .py",
    spec: "3:4 · 30fps · 5.0s"
  },
  {
    id: "08",
    slug: "08_ginkgo_bookstore",
    title: "穿楼银杏的秋日街角书屋",
    en: "Autumn Ginkgo Corner Bookstore",
    category: "street",
    season: "第一季 · 经典开篇",
    struct: "穿楼生态街角",
    motion: "金色银杏叶旋转飘落 · 落地窗暖光流转 · 街角微风拂叶",
    detail: "两层玻璃书屋环抱一株穿顶而出的金黄银杏巨树，室内藏有环形书墙与立式钢琴，门前停着复古小车与候车亭。",
    files: "7 个 .py",
    spec: "3:4 · 30fps · 5.0s"
  },
  {
    id: "09",
    slug: "09_jiangnan_teahouse",
    title: "江南烟雨石拱桥与临水茶肆",
    en: "Misty Jiangnan Canal & Teahouse",
    category: "street",
    season: "第二季 · 四季街景",
    struct: "江南水乡拱桥",
    motion: "江南细雨斜落 · 乌篷船与荷叶随水轻荡 · 檐下红灯摇曳",
    detail: "粉墙黛瓦马头墙与「听雨茶肆」二层木楼临河而立，青石拱桥横跨荷塘水道，桥畔油纸伞与垂柳点缀雨幕。",
    files: "6 个 .py",
    spec: "3:4 · 30fps · 5.0s"
  },
  {
    id: "10",
    slug: "10_cliff_lighthouse",
    title: "礁石切面上的海崖灯塔与天文屋",
    en: "Cliffside Lighthouse & Observatory",
    category: "fantasy",
    season: "第一季 · 经典开篇",
    struct: "海岸礁石切面",
    motion: "灯塔光束 360° 旋转扫海 · 海浪潮汐起伏 · 海鸥盘旋",
    detail: "红白条纹灯塔矗立在地质层理分明的海蚀崖顶，紧邻铜顶天文观测小屋、蜿蜒石阶与海面浪花切面。",
    files: "6 个 .py",
    spec: "3:4 · 30fps · 5.0s"
  },
  {
    id: "11",
    slug: "11_clocktower_tram",
    title: "黄昏欧式钟楼与复古有轨电车",
    en: "Dusk European Clocktower & Tram",
    category: "street",
    season: "第二季 · 四季街景",
    struct: "欧式街角钟楼",
    motion: "有轨电车沿弯轨滑行 · 钟楼指针走动 · 黄昏落叶轻舞",
    detail: "铜绿尖顶红砖钟楼与街角面包咖啡馆相依，鹅卵石弯道铁轨、复古绿皮电车与条纹雨棚勾勒出暮色广场。",
    files: "6 个 .py",
    spec: "3:4 · 30fps · 5.0s"
  },
  {
    id: "12",
    slug: "12_rainy_konbini",
    title: "雨夜高架桥下的 24 小时便利店",
    en: "Rainy Night Underpass Konbini",
    category: "street",
    season: "第一季 · 经典开篇",
    struct: "雨夜高架街角",
    motion: "夜雨持续落下 · 湿润柏油霓虹倒影闪烁 · 高架车灯掠过",
    detail: "混凝土高架桥墩庇护下的深夜便利店，通明冷白货架与雨夜霓虹招牌在积水路面投出强烈冷暖对比。",
    files: "6 个 .py",
    spec: "3:4 · 30fps · 5.0s"
  },
  {
    id: "13",
    slug: "13_darkroom_loft",
    title: "斜顶阁楼里的摄影暗房与桌搭",
    en: "Attic Photo Darkroom & Desk Loft",
    category: "street",
    season: "第一季 · 经典开篇",
    struct: "双区室内剖面",
    motion: "暗房红光安全灯微脉动 · 胶片挂绳轻晃 · 浮尘光斑漂移",
    detail: "斜顶阁楼一分为二：左侧是猩红安全灯下的显影槽与晾晒胶片暗房，右侧是砖墙双屏剪辑桌搭、防潮柜与公路车。",
    files: "6 个 .py",
    spec: "3:4 · 30fps · 5.0s"
  },
  {
    id: "14",
    slug: "14_snow_onsen",
    title: "雪夜温泉旅馆与竹林风吕",
    en: "Snowy Night Onsen Ryokan",
    category: "fantasy",
    season: "第二季 · 四季街景",
    struct: "雪夜露天风吕",
    motion: "漫天细雪飘落 · 露天泉池热气氤氲 · 清酒木盘随波漂浮",
    detail: "厚雪覆顶的木质日式温泉旅馆在寒夜透出障子门暖光，翠竹围篱与红枫映衬着蒸腾热雾的青玉露天汤池。",
    files: "6 个 .py",
    spec: "3:4 · 30fps · 5.0s"
  },
  {
    id: "15",
    slug: "15_steampunk_dome",
    title: "蒸汽朋克浮空温室与黄铜飞艇",
    en: "Steampunk Floating Conservatory",
    category: "fantasy",
    season: "第二季 · 幻想秘境",
    struct: "浮空浮岛飞艇",
    motion: "黄铜飞艇螺旋桨旋转悬停 · 巨型齿轮啮合转动 · 蒸汽喷涌",
    detail: "悬浮在云端之上的机械岩石浮岛，玻璃温室穹顶内藏热带植栽，岛侧黄铜齿轮组与飞艇泊位充满工业浪漫。",
    files: "6 个 .py",
    spec: "3:4 · 30fps · 5.0s"
  },
  {
    id: "16",
    slug: "16_deepsea_dome",
    title: "深海玻璃穹顶观测站",
    en: "Deep-Sea Glass Observatory Dome",
    category: "fantasy",
    season: "第二季 · 幻想秘境",
    struct: "深海海床穹顶",
    motion: "荧光水母与鱼群环游 · 科考潜艇探测光束扫射 · 气泡上升",
    detail: "坐落于荧光珊瑚礁与海床切面上的耐压玻璃观测穹顶，内部暖色控制台与外部幽蓝深海及潜水器形成戏剧反差。",
    files: "6 个 .py",
    spec: "3:4 · 30fps · 5.0s"
  }
];

const HERO_FEATURE_IDS = ["01", "04", "05", "06", "02", "03"];

let activeFilter = "all";
let globalMotionEnabled = !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
let heroIdx = 0;
let currentLightboxList = DIORAMAS;
let currentLightboxIdx = 0;
let lbMode = "3d"; // '3d' | 'video'
let lbAutoRotate = true;

let heroViewer = null;
let lbViewer = null;
let modelsMeta = {};

// IntersectionObserver: lazy-load & play only videos inside viewport
const videoObserver = new IntersectionObserver(
  (entries) => {
    for (const entry of entries) {
      const video = entry.target;
      if (entry.isIntersecting) {
        if (!video.src && video.dataset.src) {
          video.src = video.dataset.src;
          video.load();
        }
        if (globalMotionEnabled) {
          video.play().catch(() => {});
        } else {
          video.pause();
        }
      } else {
        video.pause();
      }
    }
  },
  { rootMargin: "160px 0px", threshold: 0.15 }
);

function renderGallery() {
  const grid = document.getElementById("galleryGrid");
  grid.innerHTML = "";

  const items =
    activeFilter === "all"
      ? DIORAMAS
      : DIORAMAS.filter((d) => d.category === activeFilter);
  currentLightboxList = items;

  const frag = document.createDocumentFragment();
  items.forEach((item, index) => {
    const card = document.createElement("article");
    card.className = "card";
    card.tabIndex = 0;
    card.setAttribute("role", "button");
    card.setAttribute("aria-label", `打开 ${item.id} ${item.title} 的 3D 交互展厅`);

    card.innerHTML = `
      <div class="card-media">
        <video
          muted
          loop
          playsinline
          preload="none"
          poster="media/posters/${item.slug}.jpg"
          data-src="media/videos/${item.slug}.mp4"
        ></video>
        <div class="card-top-badges">
          <span class="card-num">#${item.id}</span>
          <span class="card-live">
            <span class="live-dot" aria-hidden="true"></span>360° 3D
          </span>
        </div>
      </div>
      <div class="card-body">
        <div class="card-tag-row">
          <span class="card-struct">${item.struct}</span>
          <span class="card-season">${item.season.split(" · ")[0]}</span>
        </div>
        <h3 class="card-title">${item.title}</h3>
        <p class="card-motion">${item.motion}</p>
      </div>
    `;

    const open = () => openLightbox(index);
    card.addEventListener("click", open);
    card.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        open();
      }
    });

    frag.appendChild(card);
    videoObserver.observe(card.querySelector("video"));
  });

  grid.appendChild(frag);
}

/* Hero Interactive 3D Stage */
async function setHeroSlide(idx) {
  heroIdx = (idx + HERO_FEATURE_IDS.length) % HERO_FEATURE_IDS.length;
  const item = DIORAMAS.find((d) => d.id === HERO_FEATURE_IDS[heroIdx]);
  if (!item) return;

  document.getElementById("heroTag").textContent = `3D 交互 · ${item.struct}`;
  document.getElementById("heroTitle").textContent = item.title;
  document.getElementById("heroSub").textContent = item.motion;

  document.querySelectorAll(".stage-dot").forEach((dot, i) => {
    dot.classList.toggle("active", i === heroIdx);
    dot.setAttribute("aria-selected", String(i === heroIdx));
  });

  const loader = document.getElementById("heroLoader");
  const loaderText = document.getElementById("heroLoaderText");
  loader.hidden = false;
  loaderText.textContent = `加载 #${item.id} 3D 模型...`;

  if (heroViewer) {
    await heroViewer.load(item.slug, {
      onProgress: (pct) => {
        loaderText.textContent = `加载 3D 模型 ${pct}%`;
      },
      onLoaded: () => {
        loader.hidden = true;
      },
      onError: () => {
        loaderText.textContent = "3D 加载失败，请刷新重试";
      },
    });
  }
}

function initHeroStage() {
  const mount = document.getElementById("hero3dMount");
  const dragHint = document.getElementById("heroDragHint");

  heroViewer = new DioramaViewer3D(mount, {
    autoRotate: true,
    autoRotateSpeed: 1.0,
    onFirstInteract: () => {
      if (dragHint) dragHint.classList.add("faded");
    },
  });
  heroViewer.setActive(true);

  const dotsWrap = document.getElementById("heroDots");
  dotsWrap.innerHTML = "";
  HERO_FEATURE_IDS.forEach((id, i) => {
    const item = DIORAMAS.find((d) => d.id === id);
    const btn = document.createElement("button");
    btn.className = "stage-dot";
    btn.type = "button";
    btn.setAttribute("role", "tab");
    btn.setAttribute("aria-label", `切换到 ${item.title}`);
    btn.addEventListener("click", () => setHeroSlide(i));
    dotsWrap.appendChild(btn);
  });

  document.getElementById("heroResetBtn").addEventListener("click", (e) => {
    e.stopPropagation();
    if (heroViewer) heroViewer.resetView();
  });

  document.getElementById("heroExpandBtn").addEventListener("click", (e) => {
    e.stopPropagation();
    const featId = HERO_FEATURE_IDS[heroIdx];
    const allIndex = DIORAMAS.findIndex((d) => d.id === featId);
    currentLightboxList = DIORAMAS;
    openLightbox(allIndex >= 0 ? allIndex : 0);
  });

  setHeroSlide(0);
}

/* Global Motion Toggle for Gallery Cards */
function updateMotionState() {
  const btn = document.getElementById("motionToggleBtn");
  const label = document.getElementById("motionToggleLabel");
  btn.setAttribute("aria-pressed", String(globalMotionEnabled));
  label.textContent = globalMotionEnabled ? "卡片动效开启" : "卡片动效暂停";

  document.querySelectorAll("#galleryGrid .card").forEach((card) => {
    const v = card.querySelector("video");
    if (globalMotionEnabled) {
      const rect = card.getBoundingClientRect();
      const inView = rect.bottom > 0 && rect.top < window.innerHeight;
      if (inView) {
        if (!v.src && v.dataset.src) {
          v.src = v.dataset.src;
          v.load();
        }
        v.play().catch(() => {});
      }
    } else {
      v.pause();
    }
  });
}

/* Lightbox Mode Switch (3D vs Cycles Video) */
function setLightboxMode(mode) {
  lbMode = mode;
  const wrap3d = document.getElementById("lb3dWrap");
  const video = document.getElementById("lbVideo");
  const btn3d = document.getElementById("mode3dBtn");
  const btnVid = document.getElementById("modeVideoBtn");

  const is3d = mode === "3d";
  wrap3d.hidden = !is3d;
  video.hidden = is3d;
  btn3d.classList.toggle("active", is3d);
  btn3d.setAttribute("aria-selected", String(is3d));
  btnVid.classList.toggle("active", !is3d);
  btnVid.setAttribute("aria-selected", String(!is3d));

  if (is3d) {
    video.pause();
    if (lbViewer) lbViewer.setActive(true);
  } else {
    if (lbViewer) lbViewer.setActive(false);
    const item = currentLightboxList[currentLightboxIdx];
    if (item) {
      const targetSrc = `media/videos/${item.slug}.mp4`;
      if (!video.getAttribute("src") || !video.getAttribute("src").endsWith(targetSrc)) {
        video.poster = `media/posters/${item.slug}.jpg`;
        video.src = targetSrc;
        video.load();
      }
      video.play().catch(() => {});
    }
  }
}

/* Lightbox Open / Close */
async function openLightbox(idx) {
  currentLightboxIdx = (idx + currentLightboxList.length) % currentLightboxList.length;
  const item = currentLightboxList[currentLightboxIdx];
  if (!item) return;

  const lb = document.getElementById("lightbox");
  lb.hidden = false;
  document.body.style.overflow = "hidden";

  // Pause hero 3D loop while lightbox is open to save GPU
  if (heroViewer) heroViewer.setActive(false);

  // Lazily instantiate shared Lightbox 3D viewer once
  if (!lbViewer) {
    lbViewer = new DioramaViewer3D(document.getElementById("lb3dMount"), {
      autoRotate: lbAutoRotate,
      autoRotateSpeed: 0.9,
    });
  }

  const meta = modelsMeta[item.slug];
  document.getElementById("lbId").textContent = `#${item.id}`;
  document.getElementById("lbTag").textContent = item.struct;
  document.getElementById("lbSeason").textContent = item.season;
  document.getElementById("lbTitle").textContent = item.title;
  document.getElementById("lbEn").textContent = item.en;
  document.getElementById("lbMotion").textContent = item.motion;
  document.getElementById("lbDetail").textContent = item.detail;
  document.getElementById("lbFiles").textContent = item.files;
  document.getElementById("lbGlbSize").textContent = meta ? `${(meta.size_kb / 1024).toFixed(2)} MB` : "Draco GLB";
  document.getElementById("lbSpec").textContent = item.spec;
  document.getElementById("lbCmd").textContent = `python run_scene.py ${item.id} --mode final`;
  document.getElementById("lbSourceLink").href = `${REPO_URL}/tree/main/scenes/${item.slug}`;

  const dlGlb = document.getElementById("lbDownloadGlb");
  dlGlb.href = `media/models/${item.slug}.glb`;
  dlGlb.download = `${item.slug}.glb`;

  const dlMp4 = document.getElementById("lbDownloadMp4");
  dlMp4.href = `media/videos/${item.slug}.mp4`;
  dlMp4.download = `${item.slug}.mp4`;

  // Always default to 3D interactive mode when opening/switching
  setLightboxMode("3d");
  lbViewer.resize();
  lbViewer.setActive(true);
  lbViewer.setAutoRotate(lbAutoRotate);

  const loader = document.getElementById("lbLoader");
  const loaderText = document.getElementById("lbLoaderText");
  loader.hidden = false;
  loaderText.textContent = `加载 #${item.id} 3D 模型...`;

  await lbViewer.load(item.slug, {
    onProgress: (pct) => {
      loaderText.textContent = `加载 3D 模型 ${pct}%`;
    },
    onLoaded: (m) => {
      loader.hidden = true;
      if (m && m.size_kb) {
        document.getElementById("lbGlbSize").textContent = `${(m.size_kb / 1024).toFixed(2)} MB`;
      }
    },
    onError: () => {
      loaderText.textContent = "3D 加载失败，可切换到光追动图查看";
    },
  });
}

function closeLightbox() {
  const lb = document.getElementById("lightbox");
  const video = document.getElementById("lbVideo");
  video.pause();
  if (lbViewer) lbViewer.setActive(false);
  lb.hidden = true;
  document.body.style.overflow = "";
  if (heroViewer) heroViewer.setActive(true);
}

async function copyText(text, btn) {
  const orig = btn.textContent;
  try {
    await navigator.clipboard.writeText(text);
    btn.textContent = "已复制 ✓";
  } catch {
    const ta = document.createElement("textarea");
    ta.value = text;
    document.body.appendChild(ta);
    ta.select();
    document.execCommand("copy");
    document.body.removeChild(ta);
    btn.textContent = "已复制 ✓";
  }
  setTimeout(() => {
    btn.textContent = orig;
  }, 1600);
}

/* Boot */
async function boot() {
  modelsMeta = await getModelsMeta();
  initHeroStage();
  renderGallery();
  updateMotionState();

  document.getElementById("filterBar").addEventListener("click", (e) => {
    const pill = e.target.closest(".pill");
    if (!pill) return;
    activeFilter = pill.dataset.filter;
    document.querySelectorAll("#filterBar .pill").forEach((p) => {
      const active = p === pill;
      p.classList.toggle("active", active);
      p.setAttribute("aria-selected", String(active));
    });
    renderGallery();
  });

  document.getElementById("motionToggleBtn").addEventListener("click", () => {
    globalMotionEnabled = !globalMotionEnabled;
    updateMotionState();
  });

  document.getElementById("openRandomBtn").addEventListener("click", () => {
    currentLightboxList = DIORAMAS;
    openLightbox(Math.floor(Math.random() * DIORAMAS.length));
  });

  document.getElementById("mode3dBtn").addEventListener("click", () => setLightboxMode("3d"));
  document.getElementById("modeVideoBtn").addEventListener("click", () => setLightboxMode("video"));

  document.getElementById("lbAutoRotateBtn").addEventListener("click", (e) => {
    lbAutoRotate = !lbAutoRotate;
    e.currentTarget.classList.toggle("active", lbAutoRotate);
    if (lbViewer) lbViewer.setAutoRotate(lbAutoRotate);
  });

  document.getElementById("lbResetViewBtn").addEventListener("click", () => {
    if (lbViewer) lbViewer.resetView();
  });

  document.getElementById("lbClose").addEventListener("click", closeLightbox);
  document.getElementById("lbBackdrop").addEventListener("click", closeLightbox);
  document.getElementById("lbPrev").addEventListener("click", () => openLightbox(currentLightboxIdx - 1));
  document.getElementById("lbNext").addEventListener("click", () => openLightbox(currentLightboxIdx + 1));

  document.getElementById("lbCopyCmd").addEventListener("click", (e) => {
    copyText(document.getElementById("lbCmd").textContent, e.currentTarget);
  });

  document.getElementById("copyQuickstartBtn").addEventListener("click", (e) => {
    copyText(document.getElementById("quickstartCode").textContent, e.currentTarget);
  });

  document.addEventListener("keydown", (e) => {
    if (document.getElementById("lightbox").hidden) return;
    if (e.key === "Escape") closeLightbox();
    if (e.key === "ArrowLeft") openLightbox(currentLightboxIdx - 1);
    if (e.key === "ArrowRight") openLightbox(currentLightboxIdx + 1);
  });
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", boot);
} else {
  boot();
}
