import {
  BackSide,
  DoubleSide,
  LinearSRGBColorSpace,
  Mesh,
  MeshBasicMaterial,
  ShaderMaterial,
  SkinnedMesh,
  type Texture,
} from 'three';

// Unlit equivalents of the approved Blender materials. Colours, thickness and
// gradient stops come from the source file: do not tune them by eye here.

export function addGoldOutline(mesh: Mesh, thickness: number): void {
  const material = new MeshBasicMaterial({ side: BackSide });
  material.color.setRGB(0.92, 0.5, 0.12, LinearSRGBColorSpace);
  material.onBeforeCompile = (shader) => {
    shader.uniforms.thickness = { value: thickness };
    shader.vertexShader = shader.vertexShader
      .replace(
        '#include <common>',
        '#include <common>\nattribute float _contorno;\nuniform float thickness;',
      )
      .replace(
        '#include <project_vertex>',
        `#include <project_vertex>
        #ifdef USE_SKINNING
          vec3 outward = -normalize(transformedNormal);
        #else
          vec3 outward = normalize(normalMatrix * normal);
        #endif
        mvPosition.xyz += outward * thickness * _contorno;
        gl_Position = projectionMatrix * mvPosition;`,
      );
  };

  let outline: Mesh;
  if (mesh instanceof SkinnedMesh) {
    const skinned = new SkinnedMesh(mesh.geometry, material);
    skinned.bind(mesh.skeleton, mesh.bindMatrix);
    outline = skinned;
  } else {
    outline = new Mesh(mesh.geometry, material);
  }
  // Same array on purpose: the outline follows every shape of the body.
  if (mesh.morphTargetInfluences && mesh.morphTargetDictionary) {
    outline.morphTargetInfluences = mesh.morphTargetInfluences;
    outline.morphTargetDictionary = mesh.morphTargetDictionary;
  }
  outline.frustumCulled = false;
  mesh.add(outline);
}

export function createFlatMaterial(
  map: Texture | null,
  source: Readonly<{ emissive: MeshBasicMaterial['color'] }>,
): MeshBasicMaterial {
  const material = new MeshBasicMaterial({ side: DoubleSide });
  if (map) {
    map.anisotropy = 4;
    material.map = map;
  } else {
    material.color.copy(source.emissive);
  }
  return material;
}

export function createShadowMaterial(
  map: Texture | null,
  strength: { value: number },
): MeshBasicMaterial {
  const material = new MeshBasicMaterial({
    transparent: true,
    depthWrite: false,
    side: DoubleSide,
    map,
  });
  material.color.setRGB(0.012, 0.01, 0.016, LinearSRGBColorSpace);
  material.onBeforeCompile = (shader) => {
    shader.uniforms.strength = strength;
    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        '#include <common>\nuniform float strength;',
      )
      .replace(
        '#include <map_fragment>',
        'diffuseColor.a = min(1., texture2D(map, vMapUv).a * strength);',
      );
  };
  return material;
}

export function createSunHaloMaterial(): ShaderMaterial {
  return new ShaderMaterial({
    transparent: true,
    depthWrite: false,
    vertexShader: `varying vec3 n;
      void main() {
        n = normalize(normalMatrix * normal);
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);
      }`,
    fragmentShader: `varying vec3 n;
      float r(float x, float a, float b) { return clamp((x - a) / (b - a), 0., 1.); }
      void main() {
        float d = normalize(n).z;
        float x = sqrt(max(0., 1. - d * d)) * .975;
        float a = mix(0., .96, r(x, .49, .503));
        a = mix(a, .82, r(x, .503, .545));
        a = mix(a, .42, r(x, .545, .61));
        a = mix(a, .14, r(x, .61, .74));
        a = mix(a, 0., r(x, .74, .95));
        vec3 c = mix(vec3(1., .86, .42), vec3(1., .62, .12), r(x, .49, .55));
        c = mix(c, vec3(1., .3, .03), r(x, .55, .66));
        c = mix(c, vec3(.9, .16, .02), r(x, .66, .86));
        gl_FragColor = vec4(c, a);
        #include <colorspace_fragment>
      }`,
  });
}

export function createSunRaysMaterial(map: Texture | null): ShaderMaterial {
  return new ShaderMaterial({
    transparent: true,
    depthWrite: false,
    side: DoubleSide,
    uniforms: { map: { value: map } },
    vertexShader: `attribute vec3 _asse;
      varying float d;
      varying vec2 u;
      void main() {
        u = uv;
        d = normalize(normalMatrix * _asse).z;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);
      }`,
    fragmentShader: `uniform sampler2D map;
      varying float d;
      varying vec2 u;
      void main() {
        gl_FragColor = vec4(texture2D(map, u).rgb, 1. - clamp(d / .11, 0., 1.));
        #include <colorspace_fragment>
      }`,
  });
}
