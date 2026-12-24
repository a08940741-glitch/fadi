import * as THREE from 'three';
// The road is simulated as a straight line. Curves and hills are a bend applied in view space,
// shared by every material, so collisions stay simple and exact.
export const uBend = { value: new THREE.Vector2(0, 0) };
export const uDist = { value: 0 };
export const uTime = { value: 0 };
export function bend(mat, extra) {
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.uBend = uBend; sh.uniforms.uDist = uDist; sh.uniforms.uTime = uTime;
    sh.vertexShader = 'uniform vec2 uBend; uniform float uDist; uniform float uTime;\n' + sh.vertexShader.replace('#include <project_vertex>', `#include <project_vertex>
      { float d = max(0.0, -mvPosition.z - 9.0); mvPosition.xy += uBend * d * d; gl_Position = projectionMatrix * mvPosition; }`);
    if (extra) extra(sh);
  };
  mat.customProgramCacheKey = () => 'bend' + (extra ? extra.toString().length : '');
  return mat;
}
