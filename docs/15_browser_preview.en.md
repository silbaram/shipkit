# Explore Shipkit in a browser

[한국어](15_browser_preview.md) · **English**

[Open the preview](https://silbaram.github.io/shipkit/) · [Download Shipkit for desktop](https://github.com/silbaram/shipkit/releases/latest) · [Studio guide](12_studio_screen_guide.en.md)

The preview opens directly in your browser. For offline use, open the [HTML file](../preview/index.html) on GitHub and choose **Download raw file**. Open the saved HTML in a browser. If you have a copy of this source tree, open `preview/index.html` directly. The page includes its own models, textures, sprite sheets and viewer. It runs offline without an account, Python or Godot.

## Try the samples

Starting with the Sovereign battleship BB-38, explore 12 ships across three factions and 10 classes. Pick a ship from the fleet below or step through with the arrows. Each model and its sprites come from the same Shipkit game GLB. The viewer fits each ship to the available space. Use **Length** to compare their actual sizes. The **Triangles** count includes the hull, moving turrets and gun barrels.

| Control | What it does |
|---|---|
| **3D model** | Drag or swipe to orbit. Scroll, pinch or use **−** and **+** to zoom. Press the circular arrow to reset. |
| **Auto rotate** | Start or stop rotation. Dragging takes over. |
| **Fleet tour** | Move to the next 3D ship every six seconds. Drag or select a ship to pause. |
| **Expand view** | Select the corners icon for a closer look. Press it again or use Esc to return. |
| **Ultra gallery** | Use the arrows to browse nine renders of battleships and close-up details at Ultra quality. |
| **2D sprites** | Pick Top, Oblique, Isometric or 2:1 Pixel isometric. Drag horizontally, move the slider or use the arrows to turn the ship. |
| **Full sheet** | Browse all directions. Select a frame to enlarge it. Top has 16 frames and each other projection has 32. |
| Keyboard | Focus the model and use the arrow keys. Focus the sprite and use left or right. |
| **한국어** | Switch to Korean. **English** switches back. |

The 3D view requires WebGL 2. If it is unavailable, you can still explore the sprites. If the browser loses its graphics context in 3D, the viewer switches to sprites and returns to 3D when the context recovers. If a model fails to load, select **3D model** to retry.

The browser shows sample outputs. To change seeds, generate new ships or export game assets, use [Studio](guide/README.en.md).

Open **Credits & licenses** for the notices bundled with the page. The ships were generated with Shipkit, based on Michael Davies’ SpaceshipGenerator. See the [asset credits](13_licenses.en.md). The preview uses Three.js for rendering.

## Rebuild the preview

Only maintainers updating the samples need these steps. Use a [development checkout](10_dev_guide.en.md#environment) with the full Python environment, Godot, Node.js 24 and Chrome. Run from the repository root with a fresh fleet output folder. The build replaces the generated preview. Edit the template, styles and JavaScript in `preview/` to change the viewer.

```sh
python shipkit.py build --profile game --per-role 3 --out out/preview-fleet
python preview/make_samples.py out/preview-fleet/game
npm ci --prefix preview --ignore-scripts
npm run build --prefix preview
npm test --prefix preview
python -m zipfile -c out/shipkit-browser-preview.zip preview/index.html
```

The checks run offline on desktop and over a local HTTP server with touch emulation. For itch.io, use the HTML5 ZIP with `index.html` at its root. Test the embedded page and the desktop download link before publishing. Keep the desktop download separate.

GitHub Pages publishes from the root of the `gh-pages` branch. For updates, copy the tested `preview/index.html` to that branch as `index.html` and keep the empty `.nojekyll` file. Push the branch and check both the 3D and 2D views at the public URL.
