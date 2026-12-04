# Understanding the Gobloon joystick profile

This guide describes [Jgob5.0.12012026-1-modifier-labels.xml](activebindings/Jgob5.0.12012026-1-modifier-labels.xml).
It is a Joystick Gobloon profile for two VKB Gladiator sticks and Star Citizen.
It is a snapshot: details can change when the profile is edited.

## The big picture

```text
Physical joystick                 Gobloon profile                 Star Citizen
-----------------                ---------------                 ------------
Left or right stick
  + button, axis or hat
       |
       v
  <input>: device + control + mode
       |
       | root-action UUID
       v
  <library> root action
       |
       | action-id UUID(s)
       v
  Child action(s): remap, mode change, macro, etc.
       |
       | for a map-to-vjoy action
       v
  Virtual joystick + button/axis/hat  --------------------------> game binding
```

The **physical input** identifies what you operate. The **mode** chooses which
configuration applies. The **actions** describe what Gobloon does. A virtual
joystick output can then be associated with an in-game action.

Names such as `MAIN-TRIG-L.stage-1` are labels for people; the UUID links and
the output properties are what let you trace the configuration. A physical
button number and a virtual button number are separate identifiers and do not
have to match.

## File sections

| Section | Purpose in this profile |
| --- | --- |
| `<inputs>` | Connects a device, control and mode to a root action. |
| `<settings>` | Sets startup mode `MM_SCM` and the default macro delay. |
| `<logical-device>` | Present but empty. |
| `<library>` | Stores actions, identified by UUID, and their properties. |
| `<modes>` | Lists modes and their parent relationships. |
| `<scripts>` | Present but empty. |
| `<devices>` | Associates physical device IDs with joystick names. |
| `<virtual-devices>` | Defines the two virtual joystick outputs. |
| `<game-bindings>` | Records game-device assignments and Star Citizen action bindings. |

The XML sections are not ordered by the signal flow: an input near the top can
refer to an action much later in the library. Search for the full UUID to follow
the link, rather than assuming adjacent entries are connected.

## Physical and virtual joysticks

The `<devices>` section identifies the physical sticks:

| Stick | Physical `device-id` |
| --- | --- |
| VKBsim Gladiator NXT L | `0201231d-0003-0000-c79a-907c48f5c973` |
| VKBsim Gladiator NXT R | `0200231d-0003-0000-cd29-b7ca5282c0dc` |

An `<input>` refers to a stick by this ID, not by the visible name. A control
is identified by the combination of **device ID**, **input type** and **input
ID**. Button `1` on the left stick is not button `1` on the right stick; an
axis and a button with the same number are also different inputs.

The `<virtual-devices>` section defines output joystick `1` as the Gobloon
left stick and output joystick `2` as the Gobloon right stick. Each is
configured with eight axes, 95 buttons and four hats. In `<game-bindings>`,
`vjoy:1` is assigned to game device `js1` and `vjoy:2` to `js2`. These are
virtual outputs, not the physical device IDs.

## Inputs and actions

Each `<input>` selects a device, input type, ID and mode. Its
`<action-configuration>` contains a `<root-action>` UUID. That UUID matches
the `id` attribute of an action in `<library>`. The root action can then
reference one or more child action UUIDs inside `<actions>`.

Actions have a `type` and named `<property>` entries. Some common types here:

| Action type | What to look for |
| --- | --- |
| `root` | Entry point for an input's action tree; `<actions>` references its children. |
| `map-to-vjoy` | Virtual device, input type and input ID to send. |
| `change-mode` | A change type and one or more target modes. |
| `tempo` | Separate `<short-actions>` and `<long-actions>`, with a threshold. |
| `macro` | A sequence of `<macro-action>` entries. |
| `response-curve` | Axis response and deadzone settings. |
| `description` | A descriptive note associated with an action tree. |

This profile also contains mouse mapping, text-to-speech, smart-toggle and
logical-device actions. Not every action outputs to a virtual joystick.
`action-label` is a readable description and is not the same as the actual
`vjoy-device-id`, `vjoy-input-type` or `vjoy-input-id`.

## Worked example: L-A4.up in Modifier mode

Follow the left stick's L-A4 up button:

1. In `<inputs>`, find the left `device-id`, `button` input `11`, and mode
   `Modifier`. Its `<root-action>` is
   `3dca59bc-ce5e-4aac-9e1c-d67f012f494b`.
2. In `<library>`, find the action with that `id`. Its type is `root`, its
   label is `L-A4.up|v_inc_scan_focus_level`, and its `<actions>` contains
   `9a192401-76f6-4d0b-a2a8-33ff4dc632da`.
3. Find that child UUID in the library. It is a `map-to-vjoy` action with
   `vjoy-device-id` **1**, `vjoy-input-type` **button** and `vjoy-input-id`
   **36**.

```text
Left stick button 11 + Modifier
  -> root 3dca59bc-ce5e-4aac-9e1c-d67f012f494b
  -> map  9a192401-76f6-4d0b-a2a8-33ff4dc632da
  -> virtual joystick 1, button 36
```

The same physical button in `MM_SCM` has a different root and maps to virtual
joystick **1, button 6** instead. The profile's game-binding list associates
button 36 with `spaceship_missiles/v_weapon_bombing_hud_range_increase`.
The separately checked LIVE action map also associates `js1_button36` with
`spaceship_scanning/v_inc_scan_focus_level`. Game bindings can differ from the
profile's recorded list, so check the actual game file as well.

Similarly, the right stick's button 17 in `Modifier` has root
`3db38a9b-2c44-4650-8fb2-fe405769e0be` and label `R-C1.right`. In the current
profile that root has no child action, so it has no configured virtual output.

## Modes and the Modifier layer

The `parent` attribute records the mode inheritance tree. Child modes inherit
parent mappings and can have their own overrides:

```text
MM_SCM (startup)
├── MM_NAV
│   ├── NAV_OM_Quantum
│   ├── NAV_OM_Flight
│   └── NAV_OM_Scan
├── OM_Industrial
├── SCM_OM_Guns
├── SCM_OM_Missiles
├── SCM_OM_Scan
└── SCM_OM_TRT

Modifier (no parent specified)
```

In `MM_SCM`, left button 5 (`L-D1`) has a `change-mode` child with change type
`Temporary` and target `Modifier`. Its label describes a hold-only modifier
that reverts on release. This is a separate mode with its own inputs, not an
additional field on each button. Other modes can override the same physical
button: `OM_Industrial`, for example, has its own `L-D1` action tree, so do not
assume the modifier switch is identical in every mode.

In the current profile, the `Modifier`-mode root for `L-D1` has no child
action. The `MM_SCM` action described above is a separate configuration.

## Game bindings and tracing tips

Inside `<game-bindings>`, an entry such as
`action="spaceship_movement/v_afterburner" output="vjoy:1:button:1"` relates a
game action to a **virtual output**. Several game actions may use the same
output in different contexts. A game binding is not itself a physical joystick
input, and the profile's recorded list does not prove what is currently loaded
in the game.

To investigate any control:

1. Find its physical device in `<devices>`, then find the matching device ID,
   input type, input ID and mode in `<inputs>`.
2. Search the library for the `root-action` UUID, then follow each referenced
   `action-id`. For a `tempo`, follow short and long branches separately.
3. For each `map-to-vjoy`, note its device, input type and input ID. Search
   `<game-bindings>` for the matching `output`, if present.
4. Compare the same physical input in another mode if the behavior changes.
   Check parent modes and overrides, and remember that a label is not an output.

Keep a backup before editing. Changing a label only changes the description;
changing an ID, action reference, mode or output can change or break a mapping.
In the corrected profile, 53 `Modifier` button root labels were updated to
match the corresponding physical-input labels in `MM_SCM`; existing descriptive
labels and hat mappings were left unchanged.

## Export Modifier bindings to a spreadsheet

Run [modifier_bindings.py](modifier_bindings.py) with a Gobloon profile and the
Star Citizen `actionmaps.xml` to join the profile's explicitly configured
`Modifier` inputs to the game's explicit bindings:

```bash
python3 StarCitizen/modifier_bindings.py \
  StarCitizen/activebindings/Jgob5.0.12012026-1-modifier-labels.xml \
  "$HOME/Games/star-citizen/drive_c/Program Files/Roberts Space Industries/StarCitizen/LIVE/user/client/0/Profiles/default/actionmaps.xml" \
  -o StarCitizen/modifier-live-bindings.csv
```

Open the resulting CSV in a spreadsheet application. Each hat direction has its
own row; multiple game actions for one input are separated by ` | `. An empty
game action means no explicit binding was found, not necessarily that the game
has no default binding. The script uses the Gobloon profile's virtual-to-game
device assignments and warns if the device names in the game file do not match.
It does not calculate inherited mappings or other modes. Unsupported Modifier
action types and missing references are reported as errors.

Omit `-o` to write `<profile>_modifier_bindings.csv` next to the profile. An
existing output CSV is overwritten.
