import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const dracoLoader = new DRACOLoader();
dracoLoader.setDecoderPath('./vendor/three/draco/gltf/');

const gltfLoader = new GLTFLoader();
gltfLoader.setDRACOLoader(dracoLoader);

let modelsMetaCache = null;

export async function getModelsMeta() {
  if (modelsMetaCache) return modelsMetaCache;
  try {
    const res = await fetch('./media/models/models_meta.json');
    if (res.ok) {
      modelsMetaCache = await res.json();
      return modelsMetaCache;
    }
  } catch (err) {
    console.warn('Failed to load models_meta.json:', err);
  }
  modelsMetaCache = {};
  return modelsMetaCache;
}

export class DioramaViewer3D {
  constructor(container, options = {}) {
    this.container = container;
    this.options = options;
    this.active = false;
    this.rafId = null;
    this.currentRoot = null;
    this.loadToken = 0;
    this.defaultCamPos = new THREE.Vector3(2.4, 1.5, 2.4);
    this.defaultTarget = new THREE.Vector3(0, 0, 0);
    this.autoRotateEnabled = options.autoRotate !== false;
    this.userInteracted = false;

    // Renderer
    this.renderer = new THREE.WebGLRenderer({
      antialias: true,
      alpha: true,
      powerPreference: 'high-performance',
    });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.08;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.domElement.className = 'three-canvas';
    this.container.appendChild(this.renderer.domElement);

    // Scene & Studio PMREM Environment
    this.scene = new THREE.Scene();
    const pmrem = new THREE.PMREMGenerator(this.renderer);
    this.envRT = pmrem.fromScene(new RoomEnvironment(), 0.04);
    this.scene.environment = this.envRT.texture;
    this.scene.environmentIntensity = 0.72;
    pmrem.dispose();

    // Camera
    this.camera = new THREE.PerspectiveCamera(34, 1, 0.05, 100);
    this.camera.position.copy(this.defaultCamPos);

    // Three-point Studio Lighting (dynamically tuned for day vs night dioramas)
    this.hemiLight = new THREE.HemisphereLight(0xdce8ff, 0x2a241f, 0.85);
    this.scene.add(this.hemiLight);

    this.keyLight = new THREE.DirectionalLight(0xfff1dc, 1.75);
    this.keyLight.position.set(5, 8, 6);
    this.keyLight.castShadow = true;
    this.keyLight.shadow.mapSize.set(1024, 1024);
    this.keyLight.shadow.bias = -0.0004;
    this.scene.add(this.keyLight);

    this.fillLight = new THREE.DirectionalLight(0xa8c8ff, 0.6);
    this.fillLight.position.set(-6, 3, -4);
    this.scene.add(this.fillLight);

    this.rimLight = new THREE.DirectionalLight(0xffd7a8, 0.55);
    this.rimLight.position.set(0, 5, -7);
    this.scene.add(this.rimLight);

    // OrbitControls — silky inertia, 360° drag, zoom & pan
    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.065;
    this.controls.enablePan = true;
    this.controls.rotateSpeed = 0.78;
    this.controls.zoomSpeed = 0.9;
    this.controls.panSpeed = 0.65;
    this.controls.minDistance = 0.9;
    this.controls.maxDistance = 8.5;
    this.controls.maxPolarAngle = Math.PI * 0.92;
    this.controls.autoRotate = this.autoRotateEnabled;
    this.controls.autoRotateSpeed = options.autoRotateSpeed || 1.1;

    this.controls.addEventListener('start', () => {
      if (!this.userInteracted) {
        this.userInteracted = true;
        if (this.options.onFirstInteract) this.options.onFirstInteract();
      }
    });

    // ResizeObserver for crisp responsive canvas
    this.resizeObserver = new ResizeObserver(() => this.resize());
    this.resizeObserver.observe(this.container);
    this.resize();
  }

  resize() {
    const w = this.container.clientWidth || 400;
    const h = this.container.clientHeight || 500;
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(w, h, false);
  }

  setActive(isActive) {
    this.active = isActive;
    if (isActive && !this.rafId) {
      this.resize();
      this._tick();
    } else if (!isActive && this.rafId) {
      cancelAnimationFrame(this.rafId);
      this.rafId = null;
    }
  }

  setAutoRotate(enabled) {
    this.autoRotateEnabled = enabled;
    this.controls.autoRotate = enabled;
  }

  resetView() {
    this.camera.position.copy(this.defaultCamPos);
    this.controls.target.copy(this.defaultTarget);
    this.controls.update();
  }

  _disposeCurrent() {
    if (!this.currentRoot) return;
    this.scene.remove(this.currentRoot);
    this.currentRoot.traverse((obj) => {
      if (obj.isMesh) {
        if (obj.geometry) obj.geometry.dispose();
        const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
        for (const m of mats) {
          if (!m) continue;
          for (const k of Object.keys(m)) {
            if (m[k] && m[k].isTexture) m[k].dispose();
          }
          m.dispose();
        }
      }
    });
    this.currentRoot = null;
  }

  async load(slug, { onProgress, onLoaded, onError } = {}) {
    const token = ++this.loadToken;
    const metaAll = await getModelsMeta();
    const meta = metaAll[slug] || {
      file: `media/models/${slug}.glb`,
      cam_dir: [-0.6, 0.32, 0.72],
      bg: '#10141d',
    };

    // Apply subtle radial stage backdrop & tune tone mapping (NoToneMapping for Cycles AgX-baked GLBs!)
    const bgHex = meta.bg || '#10141d';
    this.container.style.background = `radial-gradient(circle at 50% 42%, ${bgHex}, #080a0f 92%)`;
    const c = new THREE.Color(bgHex);
    const luma = 0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b;
    const isNight = luma < 0.22;
    this.scene.environmentIntensity = isNight ? 0.36 : 0.72;
    this.hemiLight.intensity = isNight ? 0.42 : 0.88;
    this.keyLight.intensity = isNight ? 1.45 : 1.80;
    this.fillLight.intensity = isNight ? 0.38 : 0.62;
    if (meta.baked) {
      this.renderer.toneMapping = THREE.NoToneMapping;
      this.renderer.toneMappingExposure = 1.0;
    } else {
      this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
      this.renderer.toneMappingExposure = isNight ? 1.02 : 1.08;
    }

    try {
      const gltf = await new Promise((resolve, reject) => {
        gltfLoader.load(
          `./${meta.file}`,
          resolve,
          (xhr) => {
            if (onProgress && xhr.total > 0) {
              onProgress(Math.min(100, Math.round((xhr.loaded / xhr.total) * 100)));
            }
          },
          reject
        );
      });

      if (token !== this.loadToken) {
        return; // Stale request superseded by newer scene selection
      }

      this._disposeCurrent();

      const root = gltf.scene;
      // Enhance materials for crisp WebGL presentation
      root.traverse((obj) => {
        if (obj.isMesh) {
          obj.castShadow = true;
          obj.receiveShadow = true;
          const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
          for (const m of mats) {
            if (!m) continue;
            if (m.transparent && m.opacity < 0.95) {
              m.depthWrite = false;
              m.side = THREE.DoubleSide;
            }
          }
        }
      });

      // Normalize scale to ~2.2 unit bounding sphere & center at origin
      const box = new THREE.Box3().setFromObject(root);
      const size = new THREE.Vector3();
      const center = new THREE.Vector3();
      box.getSize(size);
      box.getCenter(center);

      const maxDim = Math.max(size.x, size.y, size.z, 0.001);
      const scale = 2.25 / maxDim;
      root.scale.setScalar(scale);
      root.position.set(-center.x * scale, -center.y * scale, -center.z * scale);

      // Wrap in pivot group
      const pivot = new THREE.Group();
      pivot.add(root);
      this.scene.add(pivot);
      this.currentRoot = pivot;

      // Compute exact hero camera framing from exported Blender hero direction
      const dirArr = meta.cam_dir || [-0.6, 0.32, 0.72];
      const dir = new THREE.Vector3(dirArr[0], Math.max(dirArr[1], 0.14), dirArr[2]).normalize();
      const sphere = new THREE.Box3().setFromObject(pivot).getBoundingSphere(new THREE.Sphere());
      const fovRad = THREE.MathUtils.degToRad(this.camera.fov);
      const aspect = Math.max(0.55, this.camera.aspect);
      const fitHeightDist = sphere.radius / Math.sin(fovRad / 2);
      const fitWidthDist = sphere.radius / Math.sin(Math.atan(Math.tan(fovRad / 2) * aspect));
      const zoomFactor = this.options.fitFactor || 0.74;
      const dist = Math.max(fitHeightDist, fitWidthDist) * zoomFactor;

      this.defaultTarget.set(0, 0, 0);
      this.defaultCamPos.copy(dir.multiplyScalar(dist));
      this.controls.minDistance = Math.max(0.45, sphere.radius * 0.42);
      this.controls.maxDistance = Math.max(5.5, dist * 2.6);
      this.resetView();

      if (onLoaded) onLoaded(meta);
    } catch (err) {
      if (token === this.loadToken && onError) {
        onError(err);
      }
    }
  }

  _tick() {
    if (!this.active) return;
    this.rafId = requestAnimationFrame(() => this._tick());
    this.controls.update();
    this.renderer.render(this.scene, this.camera);
  }
}
