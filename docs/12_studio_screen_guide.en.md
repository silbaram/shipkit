# 12 Shipkit Studio screen guide

[한국어](12_studio_screen_guide.md) · **English**

[Documentation](README.en.md) · [Installation and setup](guide/README.en.md#setup) · [Ship and planet tutorials](11_studio_and_pixels.en.md)

**Find your task in the table and follow the tab link for an illustrated walkthrough.** You can create planets independently of ships. To launch Studio, run this command from the project folder.

```powershell
.\bpyenv\Scripts\python.exe shipkit.py studio
```

Studio starts in English. Select **한국어** on the welcome screen or top bar to switch to Korean. Select **English** to return. Studio reopens in the selected language and saves your choice in `out/studio/startup.json`. Save your inputs before switching. You can reopen saved results from **Recent**. Screenshots show the Korean UI.

At narrow widths the tabs read **3D**, **2D**, **Planets**, **System** and **Scene**. The keyboard shortcuts below work at every width.

Open **Licenses** in the top bar or press `F1` to review commercial use and copy the ship credit. Check [game distribution and licenses](13_licenses.en.md) before release.

| Task | Tab or window | First step |
|---|---|---|
| Build one ship | [3D Model (3D 모델)](#3d-model) · `Ctrl+1` | Select **Build ship** (한 척 만들기) |
| Make a sprite sheet or slice stack | [2D Convert (2D 변환)](#2d-conversion) · `Ctrl+2` | Check the GLB filename at the top left |
| Make a rotating planet | [Planets (천체)](#celestial-bodies) · `Ctrl+3` | Choose **Live backdrop** (실시간 배경) |
| Place planets and moons around a star | [2D System (2D 항성계)](#2d-star-system) · `Ctrl+4` | Select **New** (새로 만들기) |
| Arrange planets and ships together | [2D Scene (2D 장면)](#2d-scene) · `Ctrl+5` | Select **＋ Add asset** (＋ 에셋 추가) |
| Reopen saved results | [Recent (최근 작업)](#recent-work) · `Ctrl+O` | Check the job type and output folder |
| Run in Godot | [Apply to game](#apply-to-a-game) | Select **Apply to game…** (게임에 적용…) from a 2D result or scene |

Check the **inputs on the left** against the **result on the right**. Changing an input leaves the previous result visible. Progress appears at the top right. In the screenshots, `…\` stands for the part of the folder path that varies between computers.

## First launch and tool checks

The guide opens on first launch. If you already have recent work or closed the guide, select **Start & tools** (**Help** on narrow windows) or press `F2` to reopen it. Check **Show this guide on startup** to show it on every launch. Studio stores this preference in `out/studio/startup.json`.

The first ready action is highlighted in teal. If a tool is missing, click its name next to **Needs attention** to see how to fix it.

![Studio start panel showing three workflows and their tool status](images/studio_welcome.png)

- **Open 3D** (3D 모델 열기) takes you to the ship settings. Pick a class and seed, then select **Build ship**.
- **Choose GLB…** (GLB 선택…) opens a file picker. Check the filename in **2D Convert**, choose the number of directions and select **Convert ship**.
- **Open planets** (천체 열기) lets you create a sheet bundle or live backdrop. You can write live backdrop files before installing Godot.

Select the status below a task to see its tools and versions. **Check tools** (도구 확인) also covers slices and image processing. **Copy steps** (안내 복사) copies the guidance and commands. [Install any missing packages separately](guide/README.en.md#check-your-environment).

### Recover from a missing tool

![When Godot is missing, choose its executable in the tool panel and retry the job](images/studio_tools.png)

1. Dismiss the error and select **Check tools** at the top right. The guide selects the relevant check. **Details** (상세 보기) shows the original error and log.
2. If Godot is installed, select **Choose Godot** (Godot 지정…) and pick the executable. Studio checks for version 4.x and uses the verified path until you close Studio. To keep using it, [configure the Godot path](10_dev_guide.en.md#environment).
3. After installing packages, select **Check again** (다시 확인) to refresh the status. **Retry** (다시 시도) becomes available once all tools for that task are ready. It uses the same inputs. Restart Studio if installing Node.js changed your PATH.

## 3D model

Click **Build ship** (한 척 만들기) at the bottom left. Once the ship appears, select **Pin to compare** (비교할 배 고정) → **Next** (다음) to see two ships side by side. The screenshot also shows **Options** (추가 설정) expanded.

![Fighter options on the left, pinned seed 0 and selected seed 1 in the center, and Convert to 2D at the bottom right](images/studio_3d.png)

| Location | Controls |
|---|---|
| Top left | Choose the **class, faction and variant** (함종·세력·임무형). Change the **seed** (씨앗) to vary the shape and equipment. **Prev, Next and Random** (이전·다음·무작위) load or generate the corresponding ship immediately. |
| Middle left | Use **Part** (부품 선택) to replace a component. **Options** controls output quality, wear, embedded textures and the destination folder. |
| Above the preview | Switch between oblique, top, side and underside views. **Fit** (형태 비교) fits each ship to its panel. **True scale** (실제 크기) uses the same scale for both. |
| Below the preview | Compare length and weapons. **Swap** (좌우 교체) changes the selected ship and its input values together. **Selected GLB** (선택한 GLB) at the bottom right identifies the file for **Convert to 2D** and **Export ship**. |

In this screenshot, clicking **Convert to 2D** (2D로 변환) selects `fighter_02.glb` on the right. To use `fighter_01.glb` on the left as in the next screenshot, click **Swap** first. To see more candidates, [preview four seeds](guide/README.en.md#preview-four-seeds).

## 2D conversion

Check the hull number and filename under **Source for 2D** (2D 변환 대상). If you opened an external file, click **Use selection** (선택한 함선 사용) to return to the ship selected in the 3D model tab.

![Top view of fighter_01 beside its 32-direction oblique sheet with sockets marked at 33.75°](images/studio_convert.png)

| Output | Left panel | Check the result |
|---|---|---|
| Directional sheet | Under **Game sheet**, choose **Top**, **Oblique**, **Isometric** or **2:1 Pixel Isometric**. Set **Directions** and **m / px**, then click **Convert ship**. | Use **Prev, Play and Next** to rotate. Inspect color, normal and glow layers. |
| Freely rotating slices | Choose the **slice quality** (슬라이스 품질) and preview with **Free rotation ↗** (자유 회전 ↗). | Select **Export slices** (게임용 슬라이스 내보내기) → **Use slices** (슬라이스 사용) to open the saved ship and add it to a scene. |

- **m / px** measures real-world meters per pixel. Lowering it from 0.5 to 0.25 roughly doubles the ship’s length in pixels.
- For 64×32 tiles use **2:1 Pixel Isometric**. For equal projected axis lengths choose **Isometric**. Both start at 32 directions, with 0° pointing down-right. [Compare the four grids](../pixelplanets/tools/ships/README.en.md#compare-projections).
- Turn on **Sockets** (소켓) to see color-coded weapon, engine and light positions. Hover over a point for its name. The left image shows the 0° reference. The right image shows index 3 of 32 at 33.75°.
- Use **Relink source GLB** (원본 GLB 다시 연결) to convert a sheet again. You can view an existing sheet without its GLB.

## Celestial bodies

Choose the **Planet type** (천체 종류) and **seed** at the top left. Adjust **Colors & layers** (색상과 레이어). Your choice of **Live backdrop** or **Sheet bundle** below determines which fields appear and where to preview the result.

### Live backdrop

![Terran Wet with seed 1234, a 256 px diameter and a 120-second rotation period. The preview button is enabled at the top right.](images/studio_planet_live.png)

1. Enter `256` for **Diameter** (지름) and `120` for **Rotation (s)** (자전 주기). Click **Build backdrop** (실시간 배경 만들기). A period of `0` stops rotation. Use `-120` for one full turn every 120 seconds in the opposite direction.
2. The right panel lists the controls. Click **Preview ↗** (미리보기 ↗) at the top right to [see the planet](images/studio_planet_preview.png) in a separate Godot window. Use `Space` to pause or resume, `1` for actual size, `F` to fit and `Esc` to close.
3. Click **Apply to game…** at the bottom right to run the planet on its own. To include a ship, click **Add to scene** (장면에 추가).

### Sprite sheets

![Gas giant 2 has a 64 px diameter and needs a 192×192 px cell to accommodate its rings.](images/studio_planet_sheet.png)

Set the size, frame count, cells per row and playback FPS on the left, then click **Build bundle** (묶음 만들기). The planet in the example is 64 px across. Its rings bring each cell to 192×192 px. If you entered several sizes, such as `32, 64`, switch between them below the image. **Play** (재생) animates the frames in Studio. **Preview ↗** opens Godot.

### Disabled buttons after an edit

![New seed 1235 on the left, last result 1234 and Select previous result on the right](images/studio_previous.png)

The new seed is **1235**. The last planet you built uses **1234**. Click **Rebuild backdrop** (실시간 배경 다시 만들기) on the left to use 1235. To place 1234 while keeping 1235 in the input field, click **Select previous** (이전 결과 선택) on the right. Editing the input again clears this selection.

## 2D star system

Choose which star a planet orbits and which planet a moon orbits. **Orbit** (공전) describes motion around another body. Set the planet’s own spin with the [live backdrop rotation period](#live-backdrop).

![With earth selected under sun in the left list, the preview shows its orbit and moon circling it.](images/studio_system.png)

1. Under **New** at the top left, select a central body and click **Save new system** (새 항성계 저장). To reopen a system, click **Open folder** (폴더 열기) and choose the folder containing `system.json`.
2. Select `sun` in the left list and click **Add body** (천체 추가) to add `earth`. Set the radius to `200` px and the period to `10` seconds. Click **Save addition** (추가 저장). Select `earth` before adding a moon.
3. At the bottom left, **Orbit around** (공전 대상) sets the center, **Radius** (반경) sets the distance and **Phase** (위상) sets the starting angle. At 0° the body starts on the right. Positive periods move clockwise. Leave **Diameter** blank to use the body's diameter from the smallest sheet.
4. Use **Play orbits** (공전 재생) on the right and **Reset** (처음으로) to rewind. After editing an existing body, click **Save changes** (수정 저장) and **Preview ↗**. **Add to scene** places the entire system as one item.

## 2D scene

**To place a ship in front of a planet**, click **Add to scene** on each result. If you opened this tab first, choose existing results from **＋ Add asset** on the left.

![Seven items on the left, a 960×540 canvas in the center and the selected planet’s coordinates, diameter and rotation period on the right](images/studio_layout.png)

| Location | What you can do |
|---|---|
| Top toolbar | **Save** (저장) writes the scene JSON. **Open** (열기) loads it again. **Undo** (실행 취소) reverses the last edit. |
| Item list on the left | **The top item appears in front.** If the planet hides your ship, select the ship and click **Forward** (앞으로). **Duplicate** (복제) places another copy. **Replace** (교체) affects only the selected item. |
| Center canvas | Choose a screen size above the canvas. Drag a circle or arrow to position an asset. The top left is (0, 0). These shapes are layout guides. |
| Properties on the right | Enter center X and Y and click **Update** (입력 반영). Set the diameter and rotation period for a live planet or the heading for a ship. In a narrow window, switch between **Assets / Properties** (배치 목록 / 속성) on the left. |
| Status bar | Check whether the scene is saved and whether you have edited it since the last game update. |

The selected planet is centered at (690, 270) with a diameter of 280 px. **Use source** (원본 값 사용) restores the original diameter and period for this instance. Click **Preview ↗** at the top right to [see the same layout in Godot](images/studio_game.png).

**Keep the scene JSON and the original asset folders together.** The JSON records asset paths and placements. If you move an original, select the item and click **Relink** (다시 연결) to locate it again.

When prompted to save a modified scene on close, choose **Yes** (예) to save or **Cancel** (취소) to keep editing. **No** (아니요) discards unsaved changes.

## Recent work

![Recent work shows the job type, name, seed or source GLB and output folder. The path for the selected row appears below the list.](images/studio_recent.png)

Click **Recent** (최근 작업) at the top or press `Ctrl+O`. If two entries share a name, check the **Task** (작업) column and the path below the list. Here, `fighter_01` appears as both a **3D Model** and a **32-direction oblique sheet**.

- Use the arrow keys to select a result and `Enter` to open it. `Esc` closes the window. Opening a result also updates the inputs on its tab.
- For a result missing from the list, click **Open other file** (다른 결과 파일 열기). If you moved the folder, select the old row and click **Locate moved result** (이동한 결과 찾기).
- Check [which file to open for each result](11_studio_and_pixels.en.md#reopen-or-move-a-project). For a slice bundle, select the ship from `ships.json`. To edit a scene, open the saved scene JSON.

## Apply to a game

Click **Apply to game…** (게임에 적용…) below a 2D result or at the top right of **2D Scene**. The top of the window identifies the result you are sending. The middle lists the destination and affected files. Confirm at the bottom right.

### Create a sample game

![The new example dialog shows the ShipkitGame folder, files to add and the Create new example button at the bottom right.](images/studio_example.png)

1. Select **New example** (새 예제 만들기) at the top and choose a parent folder outside your existing game.
2. Check the new folder path. Click **New example**. When the build finishes, choose **Run** (실행) or **Open project folder** (프로젝트 폴더 열기).
3. After closing Studio, open the example’s `project.godot` in Godot 4 and press `F5`. To use another PC, transfer the entire project folder.

### Connect to an existing game

![Connecting to the battle project. The dialog shows the generated scene path and the Connect for the first time button.](images/studio_connect.png)

1. Click **Link existing game** (기존 게임에 연결) and choose the game’s `project.godot`. Check the project name and folder, then click **First connection** (처음 연결).
2. When you see **Files applied** (파일 반영 완료), click **Copy scene path** (장면 경로 복사) to get `res://shipkit/<ID>/main.tscn`. Each connection has its own ID.
3. **Place the scene once in Godot.** Open your game scene. Drag the generated `main.tscn` from FileSystem under the parent node you want. Set its position and order, save and run. The origin is the center for one asset and the top left of the canvas for an edited scene.

### Update a placed scene

![The new result at the top uses seed 1234 and the selected connection uses 1235. Apply changes and Undo last update appear below.](images/studio_update.png)

Here, **1234 at the top** will replace **1235 in the selected connection**. The file list shows one change to `planet.tscn`.

| Goal | Action |
|---|---|
| Keep the current placement | Select the target under **Replace existing connection** (기존 연결 교체) and click **Apply changes** (변경 적용). Studio skips the write if the result is already up to date. |
| Keep both scenes | Click **Add separately** (별도로 추가), then place the new scene once in Godot. |
| Restore the previous version in the game | Choose **Undo last update…** (직전 적용 되돌리기…) → **Confirm rollback** (되돌리기 확인). Your current work in Studio stays intact. |

If Studio detects a conflict with a file you edited by hand, check the path it shows. Choose **Add separately** to keep the existing file. Keep Shipkit’s `out/studio/connections/` folder so you can update or roll back a connection.

## Which Save button to use

| Goal | Control | Files to keep |
|---|---|---|
| Rebuild with the same inputs | **Save settings** (설정 저장) in 3D model or Celestial bodies | Settings JSON |
| Keep editing position and order | **Save** in 2D scene | Scene JSON and source asset folders |
| Deliver files to a game developer | **Export ship**, **Export sheets**, **Export game pack** or **Export slices** | Entire exported folder |
| Run in Godot or update a linked scene | **Apply to game…** | Godot project and Studio connection records |

[Back to top](#12-shipkit-studio-screen-guide) · [More on building and recovery](../pixelplanets/README.en.md#work-in-studio) · [Troubleshooting](11_studio_and_pixels.en.md#troubleshooting)
