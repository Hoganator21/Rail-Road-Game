# Diesel Shop

Approved design references: `design/diesel_shop/10_bay.png`, `11_paint.png`, `12_snapshot.png`, `13_orbit.png`.
Scene script: `tools/cabdesign/dieselshop.py`.

## The bay
- The locomotive is pulled into Bay 2 of the "S8 Richmond Diesel Shop", over an inspection pit, with a blue flag ("STOP – MEN AT WORK") on the rail in front of it.
- The building is old and well used: worn railings and concrete, oil stains near the track. It is kept tidy because the shop has standards, so the tools are put away.
- Feel: a GTA garage customization menu combined with the Ace Combat hangar presentation (a big unit plate and stats).

## Cameras
- **Free camera:**
  - Orbit and tilt, zoom, and slide the orbit point from the nose to the tail.
  - The camera stays inside the building, above the floor and pit, and never clips into the unit.
  - Menus fade out while the camera moves.
- **Snapshot views (approved "for now"):** Hero 3/4, Cab 3/4, Trucks, Profile, Crane View, Nose On, From the Pit, Free.
  - Each view is a locked composition: position, lens and focus.
  - The right stick nudges the view a little.
  - Settings: lens, focus, exposure, shop lights, headlight, film look, and hide UI.
  - Photos save to the device.

## Liveries are per unit
- Each unit in the consist keeps its own scheme, number and weathering. Units do not all have to match.
- Scheme types:
  - Premade schemes: S8 Heritage, Pine & Gold, Midnight, Rust Belt.
  - Special skins: anniversary and heritage units. These are special premade schemes that can be mixed into a consist.
  - Custom paint by zone:
    - Upper body, lower body, band, pinstripe, lettering, frame & trucks, handrails.
    - Each color comes from the heritage colors or the full color picker.
    - Finish: Gloss / Satin / Sun Faded.
- Identity:
  - Road name: your own, or the default "S8".
  - Reporting marks: your own, or the default "S8RR".
  - Unit number: your own, or random.

## Weathering: earned on the road
Weathering is cosmetic, meaning it doesn't change how the unit runs. It builds up from how the unit is actually used rather than from a slider. Values run from 0 to 1 and are saved per unit.

| Layer | Where it shows | Builds up from | Comes off with |
|---|---|---|---|
| Road grime | lower body, frame, fuel tank, trucks | miles run (faster in wet weather: wet road spray) | shop wash |
| Dust | everything, heaviest low and at the rear | miles in dusty or dry territory | wash; rain rinses some off the upper body |
| Exhaust soot | roof, around the stack, down the long hood behind it | notch-hours (hours spent in Run 6–8) | wash (the roof only partly) |
| Brake and sand dust | trucks, wheels, the sides of the tank | air braking work, sanding | wash |
| Sun fade | upper body colors go chalky | days in service (outdoor exposure) | repaint only |
| Rust and chips | edges, steps, handrails, lower body | age plus wet miles | repaint only |

- **Shop wash:** cleans grime, dust, soot and brake dust (soot on the roof only partly). Fade and rust stay.
- **Repaint:** any paint change in the shop starts the paint fresh and clears fade and rust.
- **Hooks:** weather and territory are inputs to the weathering update.
  - Until the weather and region systems exist, the default is "clear, light dust".
  - The A-Line region pack will mark its dusty stretches (for example, yards and sand plants).
- **Preview:** the Weathering page shows each layer's level as a bar. It also offers Wash or Repaint, plus a "preview fresh" toggle so you can compare.
