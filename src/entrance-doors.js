// The leaf pivots come from the model, so the doorway and its collision bounds stay aligned.
export function entranceDoors(model, colliders) {
  const leaves = ["EntryLeft", "EntryRight"].map(name => model.getObjectByName(name));
  const [left, right] = leaves.map(leaf => leaf.getWorldPosition(leaf.position.clone()));
  const length = (right.x - left.x) / 2;
  const segments = 6;
  const thickness = 0.022;
  const bounds = leaves.map(() => Array.from({length: segments}, () => ({})));
  colliders.push(...bounds.flat());

  let angle = 0;
  let open = false;

  function pose() {
    leaves.forEach((leaf, i) => {
      const side = i === 0 ? 1 : -1;
      const hinge = i === 0 ? left : right;
      leaf.rotation.y = side * angle;
      const dx = side * Math.cos(angle) * length / segments;
      const dz = -Math.sin(angle) * length / segments;
      bounds[i].forEach((box, j) => {
        const x = hinge.x + j * dx, z = hinge.z + j * dz;
        box.minX = Math.min(x, x + dx) - thickness;
        box.maxX = Math.max(x, x + dx) + thickness;
        box.minZ = Math.min(z, z + dz) - thickness;
        box.maxZ = Math.max(z, z + dz) + thickness;
      });
    });
  }

  pose();
  return (walker, dt) => {
    const dx = Math.max(left.x - walker.x, 0, walker.x - right.x);
    const distance = Math.hypot(dx, walker.z - left.z);
    open = distance < (open ? 1.95 : 1.48);
    const target = open ? Math.PI / 2 : 0;
    const next = angle + Math.sign(target - angle) * Math.min(Math.abs(target - angle), dt * 2.8);
    if (next === angle) return false;
    angle = next;
    pose();
    return true;
  };
}

// Flush side panel in the storage wall. Its tracked bounds move with it into the pocket.
export function storageDoor(panel, closed, colliders) {
  const box = {...closed};
  colliders.push(box);
  const travel = closed.maxZ - closed.minZ;
  const start = panel.position.z;
  let offset = 0;
  let open = false;
  return (walker, dt) => {
    const dx = walker.x - (closed.minX + closed.maxX) / 2;
    const dz = walker.z - (closed.minZ + closed.maxZ) / 2;
    open = Math.hypot(dx, dz) < (open ? 1.45 : 1.05);
    const target = open ? travel : 0;
    const next = offset + Math.sign(target - offset) * Math.min(Math.abs(target - offset), dt * 1.35);
    if (next === offset) return false;
    offset = next;
    panel.position.z = start - offset;
    box.minZ = closed.minZ - offset;
    box.maxZ = closed.maxZ - offset;
    return true;
  };
}
