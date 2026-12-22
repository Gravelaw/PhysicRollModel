// The parts of three.js the band app's 3D view uses (issue 97): built once with esbuild into
// one file, physicroll/_resources/vendor/three.min.js, by build.py. The page loads that file
// only when the 3D view is turned on; it fetches nothing else.
import {
  WebGLRenderer, Scene, PerspectiveCamera, Group, Mesh, InstancedMesh, LineSegments,
  BoxGeometry, CylinderGeometry, TorusGeometry, PlaneGeometry, EdgesGeometry,
  MeshStandardMaterial, MeshBasicMaterial, LineBasicMaterial,
  AmbientLight, HemisphereLight, DirectionalLight,
  Color, Vector2, Vector3, Matrix4, Quaternion, Euler, Raycaster, Box3, Spherical,
  DoubleSide, SRGBColorSpace, REVISION
} from 'three';

window.THREE = {
  WebGLRenderer, Scene, PerspectiveCamera, Group, Mesh, InstancedMesh, LineSegments,
  BoxGeometry, CylinderGeometry, TorusGeometry, PlaneGeometry, EdgesGeometry,
  MeshStandardMaterial, MeshBasicMaterial, LineBasicMaterial,
  AmbientLight, HemisphereLight, DirectionalLight,
  Color, Vector2, Vector3, Matrix4, Quaternion, Euler, Raycaster, Box3, Spherical,
  DoubleSide, SRGBColorSpace, REVISION
};
