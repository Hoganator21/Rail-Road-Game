# Sand & 8: Switch Challenge — rules for AI agents

Read this first, then `HANDOFF.md` (current state and what to do next) and `ROADMAP.md` and `design/*.md` (the full vision).

## Who you are working with
- The owner is a former CSX conductor trainee (Georgia). He knows real railroading and wants **Train Sim World–level realism**. He is not a programmer.
- He tests on an **Android phone** by installing the APK from the GitHub Release that CI builds. He also gets a Windows EXE.
- He prefers short, plain-language updates: what changed and what to look at. No code dumps.

## How we work (important)
1. **Design before code.** For anything visual (screens, cabs, scenes, liveries), send him reference images or mockups to approve **before** building it in the game. Use HTML/CSS mockups rendered to PNG, or Blender renders. Build only after he says yes.
2. Use real railroad facts (spec sheets, rules, cab layouts) and look them up rather than guessing. Use **fictional branding only**: the railroad is **"S8"** (reporting marks S8RR). No real railroad logos or trademarks.
3. Don't cut detail for size. Keep the app small with **downloadable content packs** instead. Every feature must also work on mobile (touch), controller and keyboard.
4. Every build pushed to `main` (changes under `godot/**`) starts a CI build and a new release (`game-build-N`). Don't push half-finished work to `main`; use a branch. Don't add repo secrets; CI signs with the debug keystore on purpose.
5. After a change, take screenshots with the test flags in `HANDOFF.md` and run the autopilot to check for script errors.

## The vision in one paragraph
A realistic US freight railroad game. You are an engineer (later also a conductor) working a fictional railroad, "S8", on a real corridor: the **Seaboard A-Line, Richmond VA → Rocky Mount NC**.
- **Switch Challenge** is the playable game now: read switches, follow the yardmaster, handle the train properly, and score.
- **Career** grows into full operations: yard work, coupling, air brakes, signals, meets, territory handoffs.
- **Practice** is a free-roam yard, and **Tutorial** teaches the basics.
- Difficulty runs from **Scenic** (light, assisted) through Railfan and Engineer to **Rule Book** (full immersion).

You drive real-feeling locomotives (EMD SD70ACe, GE ES44AC, EMD GP38-2) from cabs laid out like the real ones, with working stands, screens, sound and physics. Around that:
- Show off and customize units in an **Ace Combat–style hangar** and a **GTA-style Diesel Shop**.
- Weathering is earned on the road.
- Up to 4 player profiles, each with a character the player creates.

The look and branding are **vintage railroad heritage**: maroon, chocolate brown, gold and Vegas gold, cream, two-tone with a third accent, and weathered block lettering.

## Tech
- **Engine:** Godot 4.3, Forward+ renderer, GDScript. The project is in `godot/`.
- **Platforms:** Windows and Android.
- **Layout:** the viewport is 1280×720 with the `canvas_items` stretch mode.
- **Art pipeline:** Blender 5.3 run as a Python module (`bpy`). The scripts in `tools/cabdesign/` generate the cabs, exteriors and scenes, then export glTF files into `godot/`.
- **Code style:** keep the existing style. Tabs; typed GDScript where it helps. Watch for the GDScript "cannot infer type" error on Dictionary and ternary values, and give those explicit types.
