// Bridge to the optional, pinned ply2d package. Input is a temporary self-contained GLB.
import { readFile, writeFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import { join } from 'node:path';

const [pkg, folder, mpp, minimum, maximum, colors] = process.argv.slice(2);
const importer = name => import(pathToFileURL(join(pkg, 'dist', 'importers', name + '.js')));
const { parseGlb } = await importer('glb');
const { voxelizeMesh } = await importer('voxelize');
const mesh = await parseGlb(await readFile(join(folder, 'visible.glb')));
const low = [Infinity, Infinity, Infinity], high = low.map(v => -v);
const display = value => Math.round(255 * (value / 255) ** (1 / 2.2));
for (const t of mesh.triangles) {
    for (const p of [t.a, t.b, t.c]) {
        for (let axis = 0; axis < 3; axis++) {
            low[axis] = Math.min(low[axis], p[axis]);
            high[axis] = Math.max(high[axis], p[axis]);
        }
        // Supply X, +Z, height directly. ply2d's Y-up default would reflect +Z.
        [p[1], p[2]] = [p[2], p[1]];
    }
    for (const key of ['ca', 'cb', 'cc']) {
        if (t[key]) t[key] = t[key].map(display);
    }
}
const extent = Math.max(...high.map((v, i) => v - low[i]));
if (!(extent > 0 && Number.isFinite(extent))) throw new Error('Invalid ship bounds');
// Small models need enough surface samples for barrel tips, cockpit trim and decals.
const resolution = Math.min(Number(maximum), Math.max(Number(minimum), Math.round(extent / Number(mpp))));
const volume = voxelizeMesh(mesh, { axisUp: 'z', resolution, fill: true, colors: Number(colors), normals: true });
const { w, l, h, occ, rgb, norm, mat, emi } = volume;
if (!volume.occCount) throw new Error('Empty ship');
const rgba = Buffer.alloc(w*l*h*4);
const surface = Buffer.alloc(rgba.length);
let lamps = 0;
for (let i = 0; i < occ.length; i++) {
    if (!occ[i]) continue;
    rgba[4*i] = rgb[3*i];
    rgba[4*i+1] = rgb[3*i+1];
    rgba[4*i+2] = rgb[3*i+2];
    rgba[4*i+3] = 255;
    for (let k = 0; k < 3; k++) {
        surface[4*i+k] = Math.round(127.5 * (1 + norm[3*i+k]));
    }
    // Reserve 0 for empty voxels. The shader decodes the four ply2d materials and lights.
    surface[4*i+3] = emi[i] ? 255 : 32 * (1 + mat[i]);
    lamps += emi[i];
}
await writeFile(join(folder, 'slices.rgba'), rgba);
await writeFile(join(folder, 'surface.rgba'), surface);
console.log(JSON.stringify({
    size: [w, l, h], occupied: volume.occCount, lamps, extent, resolution,
    center_m: low.map((v, i) => (v + high[i]) / 2),
    voxels_per_metre: (resolution - .001) / extent,
}));
