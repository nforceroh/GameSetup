# Star Citizen Mining & Salvaging Side Console

Design notes for a DIY industrial button box ("side console") for Star
Citizen mining and salvaging gameplay. This document captures the
requirements, control selection, layout, parts, firmware approach, and
integration with the existing dual-VKB + Joystick Gobloon setup in this
repository.

> Status: design / planning. No hardware built yet. Display is deferred
> to a possible v2.

## Summary

Build a **left-side wedge panel** with an **RP2040 (Pico module on a
carrier PCB for v1)** presenting as a standard USB HID joystick:
**24 momentary buttons + 1 mode toggle + 1 long slider + 1 rotary
encoder + 1 spare axis**. Wire it through the existing Joystick Gobloon
`OM_Industrial` mode to virtual joystick 1/2, so Star Citizen sees it
exactly like the sticks. Flight controls stay on the sticks; this panel
offloads industrial work that is currently overloaded onto shared stick
buttons and a shared axis.

Placement: immediately left of the left stick base, sloped ~20° toward
the user, slider along the front edge so it can be trimmed without
leaving the stick. Operated one-handed, by touch, with colour-coded
groups and a printed top-plate overlay.

Build path: DIY from scratch (microcontroller + switches), experienced
builder (soldering, PCB design, 3D printing). Budget: no strict limit.
Display: maybe for v2 only — the game exposes no state API, so a v2
screen could only echo the panel's own slider/mode position, not HUD
state.

## Why this is needed — current setup audit

Existing hardware (see [`../gobloon-profile-guide.md`](../gobloon-profile-guide.md)):

- Two VKB Gladiator NXT sticks (L/R), mapped via Joystick Gobloon to
  virtual joysticks `vjoy:1` / `vjoy:2` (`js1` / `js2` in game), each
  with 8 axes, 95 buttons, 4 hats.
- Gobloon modes: `MM_SCM` (startup) with children `MM_NAV`, `OM_Industrial`,
  `SCM_OM_Guns`, `SCM_OM_Missiles`, `SCM_OM_Scan`, `SCM_OM_TRT`, plus a
  hold-only `Modifier` mode.

Current industrial coverage is thin and overloaded:

- `OM_Industrial` mode has only **7 inputs** in the active profile
  ([`../activebindings/Jgob5.0.12012026-1-modifier-labels.xml`](../activebindings/Jgob5.0.12012026-1-modifier-labels.xml)):
  - Left stick button 3 (`L-A2`): tempo → `change-mode` (Switch)
  - Right stick button 3 (`R-A2`): tempo → `vjoy:2` button 3 (tap) /
    `vjoy:1` button 95 (hold)
  - Left stick buttons 27/28/29 (`L-F1/F2/F3`, labelled "Mining Mode
    Module 1/2/3"): → `vjoy:1` buttons 42/41/43
  - Left stick button 5 (`L-D1`): smart-toggle → logical device button 1
  - Event 3: text-to-speech "Industrial Mode" + `vjoy:1` button 90
- Mining/salvage game actions in [`../sc2js.txt`](../sc2js.txt) are
  crammed onto shared stick buttons and one shared axis:
  - `js1` Rz axis is **both** `v_mining_throttle` and
    `v_salvage_beam_spacing_abs`
  - `js2` button 1 is both mining laser fire and salvage focused fire
  - `js2` buttons 11–15, 21–25, 28–29, 42–44 carry the remaining
    salvage fire/focus/modifier and mining consumable actions
  - `js1` buttons 125/126 toggle/set mining vs salvage operator mode

The panel offloads all of the above. It does not duplicate flight
controls.

## Architecture

```mermaid
flowchart LR
    P["Panel: RP2040 HID joystick<br/>24 buttons · slider · encoder · mode toggle"] -->|"USB-C, hidraw"| G["Gobloon<br/>OM_Industrial mode"]
    G --> V["vJoy 1 / 2<br/>js1 / js2 in game"]
    V --> SC["Star Citizen<br/>spaceship_mining / spaceship_salvage"]
    MT["Mode toggle MINING-OFF-SALVAGE"] -->|"v_set_mining_mode / v_set_salvage_mode"| SC
```

Key idea: mining and salvage share physical buttons in-game because the
game only honours the action matching the active operator mode. The
panel exploits the same trick — one FIRE button serves both — so the
HID surface stays small and Gobloon modes do the routing.

Fallback if Gobloon will not take a third device cleanly: bind the
panel directly as `js3` in Star Citizen. Firmware is identical; only
the mapping layer changes.

## Controls needed, by type

Game actions are from the current profile (`../sc2js.txt`). "Shared"
means one physical control drives both the mining and salvage action;
the game ignores whichever does not match the active operator mode.

| Type | Control | Game action(s) | Notes |
|---|---|---|---|
| Analog axis | 100 mm slide potentiometer, linear, non-spring-return | `v_mining_throttle` / `v_salvage_beam_spacing_abs` (currently both on `js1` Rz) | The one critical axis. Coarse control; centre detent unwanted (throttle is 0–100%). Frees stick twist. |
| Analog axis (spare) | Rotary pot footprint, unwired or capped knob | Future (e.g. refuel) | Cheap insurance; wire to second ADC input. |
| Momentary | FIRE, large 22–30 mm | `v_toggle_mining_laser_fire` / `v_salvage_toggle_fire_focused` | Biggest button, top-centre, reachable without looking. |
| Momentary | Laser type / spacing-axis toggle | `v_toggle_mining_laser_type` / `v_salvage_toggle_beam_spacing_axis` | Shared. |
| Momentary ×3 | Consumables 1–3 | `v_mining_use_consumable1/2/3` | Distinct colours/shapes; mining only. |
| Momentary, guarded | Jettison volatile cargo | `v_jettison_volatile_cargo` | Flip cover or recessed red button — accidental press is expensive. |
| Momentary ×4 | Salvage fire: Fracture, Disintegrate, Left, Right | `v_salvage_toggle_fire_fracture/disintegrate/left/right` | Game-side toggles; panel buttons are momentary taps. |
| Momentary ×5 | Salvage focus: Fracture, Disintegrate, Left, Right, All | `v_salvage_focus_fracture/disintegrate/left/right/all_heads` | |
| Momentary ×3 | Cycle modifiers: Left, Structural, Right | `v_salvage_cycle_modifiers_left/structural/right` | Buttons for v1 (easy to label/debug in Gobloon); per-head encoders are a v2 option. |
| Momentary ×2 | Gimbal reset / gimbal mode | `v_salvage_reset_gimbal` / `v_salvage_toggle_gimbal_mode` | Currently share one button (`js1` 25); give each its own. |
| Momentary ×2 | Fine adjust − / + | `v_decrease/increase_mining_throttle`, `v_decrease/increase_beam_spacing` | Flank the slider ends for fine trimming while coarse-setting. |
| Encoder | Tractor distance (rotate = in/out, push spare) | `tractor_beam_vehicle_increase/decrease_distance`, `tractor_beam_increase/decrease_distance` | Relative control — encoder is correct here, a pot is not. Firmware emits two button pulses (CW/CCW). |
| Latching toggle | 3-position bat toggle: MINING · OFF · SALVAGE | `v_set_mining_mode` / `v_set_salvage_mode` | Reads as two digital inputs. Centre-off prevents accidental mode flips. |

Total HID surface: **32 buttons, 2 axes** — a standard joystick
descriptor, no keyboard emulation (avoids Wine key conflicts and gives
real axes).

### Gameplay context

- **Mining** (Prospector, MOLE, ROC): throttle controls laser power;
  consumables stabilise/boost extraction; laser type cycles heads;
  jettison dumps volatile cargo in an emergency.
- **Salvaging** (Vulture, Reclaimer): hull scraping (focused fire),
  then structural salvage — fracture mode breaks hulls into chunks,
  disintegration mode collects them ("munching"). Beam spacing spreads
  or concentrates the heads; focus selects which heads fire; modifier
  cycling adjusts per-head behaviour; gimbal controls aim assist.
- **Tractor beam**: distance in/out is a relative adjustment, hence an
  encoder rather than a slider.

## Proposed layout

Top view, ~200 × 140 mm wedge, sloped ~20°:

```text
        MINING | OFF | SALVAGE        [FIRE]        [LASER TYPE]
   [CONS 1] [CONS 2] [CONS 3]      [JETTISON - guarded]

   SALVAGE FIRE:   [FRACTURE] [DISINTEGRATE] [LEFT] [RIGHT]
   SALVAGE FOCUS:  [FRACTURE] [DISINTEGRATE] [LEFT] [RIGHT] [ALL]
   MODIFIERS:      [LEFT] [STRUCTURAL] [RIGHT]   [GIMBAL RESET] [GIMBAL MODE]

   [-]  THROTTLE / BEAM SPACING  =======================  [+]
        (100 mm slider, coarse)        (TRACTOR encoder)
```

Colour-code by group (mining amber, fracture/disintegrate distinct
hues, focus blue) and label with a printed top-plate overlay — the
panel will be operated by touch.

## Parts (BOM outline)

| Item | Spec | Qty |
|---|---|---|
| Controller | Raspberry Pi Pico (RP2040) module on carrier PCB for v1; bare RP2040 custom PCB is a v2 refinement. Teensy 4.0 is the alternative if you prefer its mature joystick library and cleaner ADC. | 1 |
| Slide potentiometer | 100 mm travel, linear, 10 kΩ, non-spring-return (Bourns/Alps type) | 1 |
| Rotary encoder | EC11-type with push, detented | 1 (+1 spare footprint) |
| Mode toggle | 3-position ON-OFF-ON bat toggle | 1 |
| Pushbuttons | 22 mm panel-mount momentary, illuminated 5 V types optional (drive LEDs via MOSFETs, not GPIO) | ~24 |
| Guarded switch | Red momentary + flip cover | 1 |
| ADC | ADS1115 (I²C) or MCP3008 (SPI) for the slider — RP2040's onboard ADC is noisy; add RC filter + firmware averaging either way | 1 |
| Enclosure | 3D-printed PETG/ASA wedge (avoid PLA heat warp), M3 inserts, rear USB-C exit, rubber feet | 1 |
| Misc | USB-C cable, 10 kΩ pullups / RC debounce parts, printed overlay label sheet | — |

Pin budget: 24 buttons + 2 mode + encoder A/B/push + slider ≈ 30
signals. Pico exposes 26 GPIOs, so either use a button matrix (e.g.
6×5 on 11 pins) or an MCP23017 I²C expander on the carrier. Matrix is
simpler and fully adequate at human press speeds.

## Firmware outline

Dumb HID joystick: every physical control maps to a fixed HID
button/axis, always active. All mining-vs-salvage intelligence lives
in Gobloon modes and in-game bindings, mirroring the current profile.

```cpp
#include <Adafruit_TinyUSB.h>
Adafruit_USBD_HID usb_hid;
uint8_t hid_report[] = { /* joystick descriptor: 2 axes, 32 buttons */ };
// loop: debounce buttons (5-10 ms), read slider via ADS1115 + moving average,
// encoder ISR sets CW/CCW pulse flags (50 ms button pulses), send HID report
```

Key details:

- Encoder pulses must be long enough for Gobloon/Wine to register
  (~50 ms).
- Slider needs averaging (16–32 samples) plus a deadband at the ends.
- Use the Pico's default VID `2e8a` for v1 to avoid USB-IF vendor-ID
  licensing.

## Integration with the existing setup

1. **udev:** add the Pico VID to the existing rule in
   [`../README.md`](../README.md) —
   `ATTRS{idVendor}=="231d|3344|044f|2e8a"` in
   `/etc/udev/rules.d/40-starcitizen-joystick-uaccess.rules`, reload,
   replug, verify the `uaccess` ACL on the new `/dev/hidraw*` node.
2. **Gobloon:** add the panel as a third physical device; map its
   inputs in `OM_Industrial` (parent `MM_SCM`, so flight mappings
   inherit) onto free `vjoy:1` buttons. Audit
   [`../sc2js.txt`](../sc2js.txt) first and avoid `js1` 41–43, 90 and
   `js2` 3/95 already used in that mode. Map the slider to `vjoy:1` Rz
   in this mode only, replacing stick twist for industrial work.
3. **Star Citizen:** bind each `js1` button to both its mining and
   salvage actions (e.g. FIRE → `v_toggle_mining_laser_fire` +
   `v_salvage_toggle_fire_focused`); the inactive-mode action is
   ignored by the game.
4. **Test:** verify with `jstest`/`evtest` on Linux first, then the
   in-game binding screen, then a Prospector/Vulture session.

## Build order

1. Breadboard/Pico prototype: slider + encoder + 4 buttons, confirm
   HID enumeration and Wine visibility.
2. Full button matrix + Gobloon `OM_Industrial` mapping table (panel
   control → vjoy button → SC action), validated in-game.
3. Carrier PCB + printed enclosure + overlay labels.
4. V2 candidates: OLED echo display, per-head modifier encoders,
   custom RP2040 PCB, LED state mirroring via Gobloon smart-toggle
   (note: game toggle state can drift from panel LEDs — HUD remains
   source of truth).

## Next artifacts

- Mapping spreadsheet in the style of
  [`../modifier-live-bindings.csv`](../modifier-live-bindings.csv)
  (panel control → HID button/axis → vjoy output → SC action).
- Firmware skeleton (RP2040 / TinyUSB HID joystick).
- CAD dimensions for the wedge sized to the left-stick position.

## References

- [`../gobloon-profile-guide.md`](../gobloon-profile-guide.md) — Gobloon
  profile structure, modes, and tracing tips.
- [`../sc2js.txt`](../sc2js.txt) — current vjoy → Star Citizen action
  bindings.
- [`../README.md`](../README.md) — Linux/Wine + Gobloon setup, udev
  hidraw rules.
- Star Citizen Wiki: Mining, Salvage (hull scraping + structural
  salvage / "munching"), Tractor beam.
