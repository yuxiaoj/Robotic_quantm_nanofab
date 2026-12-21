import * as THREE from 'three';

// Sample short bends densely and keep the rest of each collision rod straight.
// The same cubic control points can be edited in the Blender export.
class Jacket extends THREE.Curve {
  constructor(nodes, radius) {
    super();
    const shifted = nodes.slice();
    // Broaden near-horizontal loops by sharing the deviation between the
    // inside and the outside of each bend. Keep both support heights.
    for (let i = 1; i < nodes.length-1; i++) {
      const left = nodes[i].clone().sub(nodes[i-1]);
      const right = nodes[i+1].clone().sub(nodes[i]);
      const run = Math.min(left.length(), right.length());
      left.normalize();
      right.normalize();
      const flat = Math.max(0, 1 - 25*(left.z**2 + right.z**2))**2;
      const outward = left.sub(right);
      const span = Math.min(.07*run, radius / Math.max(outward.length(), 1e-8));
      outward.z = 0;
      shifted[i] = nodes[i].clone().addScaledVector(outward, span*flat);
    }
    this.rings = [nodes[0]];
    this.axes = [shifted[1].clone().sub(nodes[0]).normalize()];
    for (let i = 1; i < shifted.length-1; i++) {
      const pivot = shifted[i];
      const left = pivot.clone().sub(shifted[i-1]);
      const right = shifted[i+1].clone().sub(pivot);
      const run = .48 * Math.min(left.length(), right.length());
      left.normalize();
      right.normalize();
      const cosHalf = .5*left.clone().add(right).length();
      const sinHalf = .5*left.distanceTo(right);
      // A circular fillet misses the pivot by setback*tan(turn/4).
      const gap = .7*radius + pivot.distanceTo(nodes[i]);
      const reach = gap * (1 + cosHalf) / Math.max(sinHalf, 1e-8);
      // Give the inside of a sharp bend room to turn under a strong pull.
      const inside = 1.04*radius*sinHalf / Math.max(.3, cosHalf);
      const setback = Math.min(run, Math.max(1.45*radius, reach, inside));
      const arm = (4/3) * setback * cosHalf / (1 + cosHalf);
      const start = pivot.clone().addScaledVector(left, -setback);
      const end = pivot.clone().addScaledVector(right, setback);
      const bend = new THREE.CubicBezierCurve3(start, start.clone().addScaledVector(left, arm),
                                               end.clone().addScaledVector(right, -arm), end);
      this.rings.push(start);
      this.axes.push(left);
      for (let j = 1; j < 6; j++) {
        this.rings.push(bend.getPoint(j/6));
        this.axes.push(bend.getTangent(j/6));
      }
      this.rings.push(end);
      this.axes.push(right);
    }
    this.rings.push(nodes.at(-1));
    this.axes.push(this.axes.at(-1));
  }

  // TubeGeometry samples i/segments. Use each precomputed ring exactly once.
  getPointAt(u, target = new THREE.Vector3()) {
    return target.copy(this.rings[Math.round(u*(this.rings.length-1))]);
  }

  getTangentAt(u, target = new THREE.Vector3()) {
    return target.copy(this.axes[Math.round(u*(this.axes.length-1))]);
  }
}

export function jacketGeometry(nodes, radius) {
  const path = new Jacket(nodes, radius);
  return new THREE.TubeGeometry(path, path.rings.length-1, radius, 16);
}
