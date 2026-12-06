# Handoff — state of the project (Dec 6, 2026)

## Where things stand
**Last released build:** game-build-24.
- That build has: lite and HD cabs on the approved layouts, and content packs v2.
- After it, these were finished but not yet released (they are in the commits on top of build 24):
  - **New title screen.** A still image of all three locomotives on the Richmond triple crossing (`godot/textures/ui/title_bg.jpg`), with the "SAND & 8 / SWITCH CHALLENGE" weathered block-letter logo.
    - Floating menu: Continue / Play / Locomotives / Profile / Download Content / Settings / Quit, plus a profile card.
    - The old title video and the constant horn are gone. The 3D world is turned off behind the title.
  - **Settings.** Audio and Display are their own submenus (sliders with −/+ buttons). There is also a Storage page.
  - **Download Content page.** It explains how packs work and lists the packs with size, status and Download All.
  - **Play page.** Switch Challenge works. Career, Practice and Tutorial show "coming soon".
  - **Diesel Shop** (Locomotives → DIESEL SHOP). Design: `design/DIESEL_SHOP.md`. Approved mockups: `design/diesel_shop/10–13*.png`.
    - A live 3D bay running in its own SubViewport world (`scripts/shop.gd`): an orbit camera kept inside the building and out of the locomotive, plus 8 snapshot views.
    - Menus (`scripts/shop_ui.gd`):
      - Premade schemes, including the anniversary and heritage specials.
      - Paint by zone: palette, HSV sliders, finish.
      - Road name, reporting marks and unit number.
      - Weathering bars with Wash and Repaint.
      - Snapshot mode: lens, exposure, lights, headlight, film looks and Take Photo.
    - Liveries are **per unit** and saved in `user://fleet.cfg` (`scripts/livery.gd`).
    - **Earned weathering:** `main.gd::_wear_units` adds grime, dust, soot, brake dust, fade and rust while running. Weather and territory are stubbed as "clear, light dust" until those systems exist.
  - **Detailed exteriors** are exported to `godot/models_ext/*.glb`. They use paint-zone materials and are painted by `shaders/loco_paint.gdshader`. Lettering is drawn with Label3D on marker empties so names and numbers can change.

## Next steps, in order (agreed with the owner)
1. **Exteriors in the running game (step 3).**
   - Replace the procedural exteriors in `cab.gd` (`_exterior_*`) and the trailing units/consist with `models_ext/*.glb` plus `Livery.apply()`. Each unit should use its own saved livery and weathering.
   - **Fix the wide-cab nose.** The owner says the front nose area of the SD70ACe and ES44AC "isn't designed correct". Get reference photos and a mockup approved first.
   - Then push **one** build to `main` so the owner can test title + settings + downloads + shop + exteriors together.
2. **Locomotive hangar (Ace Combat style).**
   - Mockups are in `design/menu_v2/` (hangar renders).
   - Content: a stats/spec sheet (HP, starting and continuous tractive effort, dynamic brake, top speed, trucks, gearing, fuel), View Cab, and a link to the Diesel Shop.
   - Verified figures:
     - **SD70ACe:** 4,300 hp, 191,000 lb starting / 157,000 lb continuous @ 12 mph, 106,000 lb dynamic brake, 70 mph, 4,900 gal.
     - **ES44AC:** 4,400 hp, 183,000 / 166,000 lb @ 13.7 mph, 70 mph, 5,000 gal.
     - **GP38-2:** 2,000 hp, 61,000 / 54,700 lb @ 11.1 mph, 65 mph, B-B.
3. **Play setup.**
   - Difficulty: Scenic / Railfan / Engineer / Rule Book.
   - **Profiles:** up to 4. Each has a name, male/female, and a character customization menu.
   - **Characters:** never visible inside the cab. On the ground the player chooses first person (hands and feet visible) or GTA-style third person. Characters must look believable, and character content comes as a download pack later.
4. **Title scene fixes.**
   - The red SD70ACe's track can't realistically pass under the green viaduct; the clearance is off by a few feet.
   - Then a realism pass: skyline, trees, ground clutter, haze.
   - Source: `tools/cabdesign/triple.py`.
5. Second cab layout per locomotive (the owner wants alternates later).
6. **Weather and regions.** Feed rain, dust and sun into `Livery.wear()`. The A-Line region pack marks the dusty stretches.
7. Everything else is in `ROADMAP.md`, `design/OVERVIEW.md`, `CAREER.md`, `SIGNALS.md`, `TRAFFIC.md` and `YARD_OPS.md`.

## Build, release and packs
- **Build:** `.github/workflows/build-game.yml` builds the Android APK and the Windows EXE on every push to `main` that touches `godot/**`. It creates the release `game-build-N`.
- **Signing:** the debug keystore. This is intentional; don't add secrets.
- **Content packs (HD cabs):** `.pck` files on the release tagged `content-packs`, named `<id>_<platform>_v<PACK_VERSION>.pck`. `PACK_VERSION` is 2, in `scripts/packs.gd`. Bump it when the packs change. The builder is `tools/make_pack_presets.py`.
- **App size:** the base app has the lite cabs. Keep big assets in packs.

## Testing (Godot 4.3 binary)
- Screenshots of a title page:
  ```
  godot --path godot --rendering-driver vulkan --resolution 1280x720 -- --title --shots=OUT --shot-times=4 --title-page=settings
  ```
- Screenshots of a Diesel Shop page: use the same command with `--shop-page=main|paint|weather|snapshot|schemes|number`.
- Shop camera views on their own:
  ```
  godot --path godot --script res://devtools/shop_shots.gd -- OUTDIR sd70ace|modern|classic hero,cab,... [scheme] [weather0..1]
  ```
- Cab and run testing:
  - Locomotive and cab: `--loco=`, `--layout=`, `--look=`.
  - Run setup: `--seed=`, `--quality=`.
  - `--nohud` hides the HUD.
  - `--autopilot` or `--autopilot-dumb` (prints AUTOTEST lines; check the output for `SCRIPT ERROR`).
- Headless Linux: wrap in `xvfb-run -a`.

## Blender pipeline (`tools/cabdesign/`)
- **Setup:** Blender 5.3 as a Python module (`pip install bpy` in a venv). Run as `python script.py -- args`.
- **The scripts still have hard-coded paths** from the old machine: `/home/claude/cabdesign/…` (they `exec` each other) and `/tmp/…` (fonts and outputs). Point those at `tools/cabdesign/` and a local temp folder first.
- **Fonts:**
  - Barlow Condensed and the other OFL fonts are in `godot/fonts/`.
  - The logo font experiments are in `design/title/`.
- **Script map:**
  - **Cabs:**
    - `blockout.py`: the approved gray-box cab layouts, plus `export`, `hd`, `lhf` and `repaint` modes.
    - `build_cab.py`: HD materials, seats and bakes.
  - **Exteriors and title scene:**
    - `exteriors.py`: the detailed exteriors and the `LIVERIES` (including `s8`).
    - `triple.py`: the title scene.
  - **Diesel Shop and review renders:**
    - `dieselshop.py`: shop renders.
    - `export_ext.py` and `export_shop.py`: export to `godot/models_ext/`.
    - `hangar.py` and `locoview.py`: review renders.
- **Coordinates:** Blender Z-up with the front toward +Y. After glTF export, Godot is Y-up with the front toward −Z.
  - Label3D text on exported marker empties needs `rotation.x = -PI/2`.
  - Blender procedural material colors don't export. Godot assigns colors by material name instead (see `livery.gd` `FIXED` and `shop.gd` `MATS`).

## Gotchas
- A SubViewportContainer under a CanvasLayer doesn't size itself. Set its size every frame (see `shop_ui._process`).
- `title.gd` and `shop_ui.gd` build their UI in code. The styling constants are CREAM `#ecd9a6`, GOLD `#d9a83a`, VGOLD `#c5b358`, MAROON `#5c1712` and INK `#140d09`, with Barlow Condensed Black and Bold.
- The menu mockups' shared style is in `design/menu_v2/s8.css`.
