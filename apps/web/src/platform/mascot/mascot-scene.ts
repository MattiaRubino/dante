import {
  AnimationMixer,
  Group,
  LoopOnce,
  MathUtils,
  Mesh,
  MeshStandardMaterial,
  NoToneMapping,
  OrthographicCamera,
  Scene,
  Vector3,
  WebGLRenderer,
  type AnimationAction,
  type Object3D,
} from 'three';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

import { MASCOT_FRAME_HEIGHT, MASCOT_VIEW_CENTER } from './mascot-frame';
import {
  addGoldOutline,
  createFlatMaterial,
  createShadowMaterial,
  createSunHaloMaterial,
  createSunRaysMaterial,
} from './mascot-materials';

const CLIP_FPS = 30;
const CAMERA_DISTANCE = 60;
const CAMERA_ELEVATION = MathUtils.degToRad(7);
const MAX_PIXEL_RATIO = 2;
const GOLD_LINE_OUTLINE = 0.0065;
const BODY_OUTLINE = 0.0115;
/** Put away, the headphones are only a dot inside the body: not drawn at all. */
const HEADPHONES = 'Cuffie';
const PUT_AWAY_SCALE = 0.02;

export type MascotHeading = 'left' | 'right';

export type MascotPose = Readonly<{ clip: string; seconds: number }>;

export type MascotScene = Readonly<{
  /** Fits the model frame to the canvas height; the width shows more ground. */
  resize: (width: number, height: number) => void;
  setPose: (clip: string, seconds: number) => void;
  /** Shows `to` over `from`: weight 0 is all `from`, weight 1 is all `to`. */
  setBlend: (from: MascotPose, to: MascotPose, weight: number) => void;
  /** Scales the cat, its paws staying on the ground. */
  setSize: (scale: number) => void;
  setPlacement: (x: number, heading: MascotHeading) => void;
  /** Degrees around the cat, wherever it stands. The approved side view is 90. */
  setView: (azimuth: number) => void;
  render: () => void;
  dispose: () => void;
}>;

type ShadowTracks = Readonly<
  Record<string, Readonly<Record<string, number[]>>>
>;

function isShadowTracks(value: unknown): value is ShadowTracks {
  return typeof value === 'object' && value !== null;
}

function shadowName(mesh: Object3D, names: ReadonlySet<string>): string {
  for (let node: Object3D | null = mesh; node; node = node.parent) {
    if (names.has(node.name)) {
      return node.name;
    }
  }
  throw new Error(`Mascot shadow without strength data: ${mesh.name}`);
}

function sampleTrack(track: readonly number[], seconds: number): number {
  const frame = Math.max(0, seconds * CLIP_FPS);
  const index = Math.min(track.length - 1, Math.floor(frame + 1e-6));
  const from = track[index] ?? 1;
  const to = track[Math.min(track.length - 1, index + 1)] ?? from;
  return from + (to - from) * Math.max(0, Math.min(1, frame - index));
}

export async function createMascotScene(
  canvas: HTMLCanvasElement,
  modelUrl: string,
  signal: AbortSignal,
): Promise<MascotScene> {
  const response = await fetch(modelUrl, { signal });
  if (!response.ok) {
    throw new Error(`Mascot model unavailable: ${response.status}`);
  }
  const gltf = await new GLTFLoader()
    .setMeshoptDecoder(MeshoptDecoder)
    .parseAsync(await response.arrayBuffer(), '');
  signal.throwIfAborted();

  const renderer = new WebGLRenderer({ canvas, alpha: true, antialias: true });
  renderer.toneMapping = NoToneMapping;
  renderer.setClearColor(0, 0);

  const scene = new Scene();
  const camera = new OrthographicCamera(-1, 1, 1, -1, 0.1, 200);
  const place = new Group();
  place.add(gltf.scene);
  scene.add(place);

  const shadowTracks: unknown = gltf.scene.userData.shadows;
  if (!isShadowTracks(shadowTracks)) {
    throw new Error('Mascot model without shadow data');
  }
  const shadowNames = new Set(
    Object.values(shadowTracks).flatMap((tracks) => Object.keys(tracks)),
  );
  const shadows: { name: string; strength: { value: number } }[] = [];
  const meshes: Mesh[] = [];
  gltf.scene.traverse((node) => {
    if (node instanceof Mesh) {
      meshes.push(node as Mesh);
    }
  });

  for (const mesh of meshes) {
    const source = mesh.material;
    if (!(source instanceof MeshStandardMaterial)) {
      throw new Error(`Unexpected mascot material: ${mesh.name}`);
    }
    mesh.frustumCulled = false;
    if (source.name === 'Ombra' || source.name === 'Ombra zampa') {
      const strength = { value: 1 };
      mesh.material = createShadowMaterial(
        source.map ?? source.emissiveMap,
        strength,
      );
      mesh.renderOrder = -2;
      shadows.push({ name: shadowName(mesh, shadowNames), strength });
    } else if (source.name === 'Dante Alone') {
      mesh.material = createSunHaloMaterial();
      mesh.renderOrder = 2;
    } else if (source.name === 'Dante Raggi') {
      mesh.material = createSunRaysMaterial(source.emissiveMap);
      mesh.renderOrder = 3;
    } else {
      mesh.material = createFlatMaterial(source.emissiveMap, source);
      if (mesh.geometry.hasAttribute('_contorno')) {
        addGoldOutline(
          mesh,
          source.name === 'Dante Gold' ? GOLD_LINE_OUTLINE : BODY_OUTLINE,
        );
      }
    }
  }

  const mixer = new AnimationMixer(gltf.scene);
  const actions = new Map<string, AnimationAction>();
  for (const clip of gltf.animations) {
    const action = mixer.clipAction(clip);
    action.setLoop(LoopOnce, 1);
    action.clampWhenFinished = true;
    action.play();
    action.paused = true;
    action.enabled = false;
    actions.set(clip.name, action);
  }

  const headphones = gltf.scene.getObjectByName(HEADPHONES);
  const applyPoses = (poses: readonly (MascotPose & { weight: number })[]) => {
    for (const action of actions.values()) {
      action.enabled = false;
    }
    const parts = poses.map(({ clip, seconds, weight }) => {
      const action = actions.get(clip);
      const tracks = shadowTracks[clip];
      if (!action || !tracks) {
        throw new Error(`Unknown mascot clip: ${clip}`);
      }
      action.enabled = true;
      action.setEffectiveWeight(weight);
      action.time = seconds;
      action.paused = true;
      return { tracks, seconds, weight };
    });
    mixer.update(0);
    for (const { name, strength } of shadows) {
      strength.value = parts.reduce(
        (total, { tracks, seconds, weight }) =>
          total + weight * sampleTrack(tracks[name] ?? [1], seconds),
        0,
      );
    }
    if (headphones) {
      headphones.visible = headphones.scale.x > PUT_AWAY_SCALE;
    }
  };

  const target = new Vector3();
  const halfHeight = MASCOT_FRAME_HEIGHT / 2;
  let halfWidth = halfHeight;
  let azimuth = Math.PI / 2;

  return {
    resize(width, height) {
      renderer.setPixelRatio(
        Math.min(window.devicePixelRatio, MAX_PIXEL_RATIO),
      );
      renderer.setSize(width, height, false);
      halfWidth = halfHeight * (width / height);
    },
    setPose(clip, seconds) {
      applyPoses([{ clip, seconds, weight: 1 }]);
    },
    setBlend(from, to, weight) {
      applyPoses([
        { ...from, weight: 1 - weight },
        { ...to, weight },
      ]);
    },
    setSize(scale) {
      place.scale.setScalar(scale);
    },
    setPlacement(x, heading) {
      place.rotation.y = heading === 'right' ? Math.PI : 0;
      place.position.set(0, 0, -x);
    },
    setView(degrees) {
      azimuth = MathUtils.degToRad(degrees);
    },
    render() {
      // The camera orbits the cat, while the shifted frame keeps the cat at its
      // own place on the stage: turning the view never moves it over the text.
      const x = -place.position.z;
      target.set(0, MASCOT_VIEW_CENTER, -x);
      camera.position
        .set(
          Math.sin(azimuth) * Math.cos(CAMERA_ELEVATION),
          Math.sin(CAMERA_ELEVATION),
          Math.cos(azimuth) * Math.cos(CAMERA_ELEVATION),
        )
        .multiplyScalar(CAMERA_DISTANCE)
        .add(target);
      camera.lookAt(target);
      camera.left = -halfWidth - x;
      camera.right = halfWidth - x;
      camera.top = halfHeight;
      camera.bottom = -halfHeight;
      camera.updateProjectionMatrix();
      renderer.render(scene, camera);
    },
    dispose() {
      mixer.stopAllAction();
      scene.traverse((node) => {
        if (node instanceof Mesh) {
          const mesh = node as Mesh;
          mesh.geometry.dispose();
          for (const material of [mesh.material].flat()) {
            if ('map' in material && material.map) {
              (material.map as { dispose: () => void }).dispose();
            }
            material.dispose();
          }
        }
      });
      renderer.dispose();
      renderer.forceContextLoss();
    },
  };
}
