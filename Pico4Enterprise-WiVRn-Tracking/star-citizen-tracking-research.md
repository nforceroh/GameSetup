# Star Citizen tracking: official RSI findings

Scope: distinguish head/camera tracking, eye gaze, facial animation and native
VR for a Pico 4 Enterprise / WiVRn / oscavmgr setup on Fedora. Only official
RSI/CIG documentation or CIG-authored announcements are used below. The
support articles were checked alongside the linked developer announcements;
they describe an evolving alpha, not a guarantee for a particular build or
headset. The dates below are those displayed by the sources.

## Yes, separate head tracking exists

- RSI calls camera movement driven by head orientation **Freelook**. It can
  use the mouse (documented default `Z`), a webcam and software that detects
  head orientation, in-game Faceware tracking, TrackIR or Tobii. TrackIR and
  Tobii require additional hardware/software not bundled with Star Citizen.
  This is separate from webcam facial expressions being sent to a character.
  [RSI: FOIP, VOIP, and Freelook Guide — “Freelook”](https://support.robertsspaceindustries.com/hc/en-us/articles/360009579674-FOIP-VOIP-and-Freelook-Guide)
- RSI’s troubleshooting article describes **TrackIR** as third-party
  hardware/software that tracks head movements to control the in-game camera.
  It instructs users to select the TrackIR device in **Options → Comms →
  Head Tracking Source**, and set **Head Tracking Enabled (Toggle)** to Yes.
  It also discusses pitch/yaw sensitivity, recentering and raw input. This is
  the official TrackIR setup reference; the guide above links to it.
  [RSI: Troubleshooting FOIP, VOIP, and Faceware — “TrackIR Setup”](https://support.robertsspaceindustries.com/hc/en-us/articles/360033246154-Troubleshooting-FOIP-VOIP-and-Faceware)
- RSI’s **Tobii Eye Tracker 5** article documents selecting **Tobii** under
  **Options → Comms, FoIP, & Head Tracking → Head Tracking - General - Source**
  for “head and eye tracking in-game.” It describes **Extended View** (a
  larger field of view), and explicitly says head position can move the
  in-game camera through **Use Position Offsets in Cockpits**. The
  **Input Gaze Method → Camera Boost** option (beta in the article) tracks
  how far the head turns/moves away from screen center while the user looks
  around, to aid eye-movement tracking and refine the in-game camera without
  drastic head/eye movement. RSI separately lists screen-size restrictions
  for eye tracking (27" at 16:9 / 30" at 21:9) and none for head tracking.
  Thus Tobii is documented for head tracking and eye/gaze-assisted camera
  control; its source selection is **not** documented as facial animation.
  The article does not establish a separate universal gaze input, a gaze-only
  source option, or equivalence to a Pico’s gaze protocol.
  [RSI: Tobii Eye Tracker 5 — “Tobii Eye Tracker 5 Options in Star Citizen” and “Camera Boost”](https://support.robertsspaceindustries.com/hc/en-us/articles/1500000238362-Tobii-Eye-Tracker-5)

## FOIP is facial animation, not head or eye input

- RSI defines **FOIP (Face Over Internet Protocol)** as using a webcam to
  capture facial expressions and mimic them on the in-game character in real
  time, using Faceware. It calls **VOIP** voice transmission through a
  microphone. The guide explicitly recommends trimming facial hair so the
  **lips are visible**; this makes FOIP the documented route for facial/lip
  animation, not the Tobii source selection. The guide has a separate
  **Enable FOIP (Facial tracking)** setting under Faceware, plus camera
  selection and calibration. The troubleshooting guide says orange dots
  alone are not proof of calibration; the preview must say **Calibrated:
  True**. It also notes FOIP, VOIP and Freelook are still under development.
  [RSI: FOIP, VOIP, and Freelook Guide](https://support.robertsspaceindustries.com/hc/en-us/articles/360009579674-FOIP-VOIP-and-Freelook-Guide);
  [RSI: Troubleshooting FOIP, VOIP, and Faceware — “FoIP is not working” and “Calibrated Text Reading False”](https://support.robertsspaceindustries.com/hc/en-us/articles/360033246154-Troubleshooting-FOIP-VOIP-and-Faceware)
- The sources above use webcam/Faceware for FOIP. They do not document
  ingesting Pico/oscavmgr face blendshapes, an OpenXR face-tracking extension
  for FOIP, or a Linux adapter. The absence of documentation is not proof of
  impossibility; it means none of those routes can be claimed as supported
  from these sources. Separately, CIG’s 4.5 experimental-VR announcement
  explicitly listed **face and eye tracking integration** as future work
  (not a shipped feature in that announcement); its 4.6 update subsequently
  introduced **eye tracking for the stereo cursor** as a small experiment
  tested only on a **Pimax Crystal Super** by the developer. That update
  does not announce facial animation integration or Pico support. Do not
  conflate VR eye tracking, Tobii and FOIP.
  [CIG/Silvan: 4.5 VR announcement — “Looking Forward”](https://robertsspaceindustries.com/spectrum/community/SC/forum/1/thread/star-citizen-vr-support-experimental-release);
  [CIG/Silvan: 4.6 VR update — “Eye Tracking Support”](https://robertsspaceindustries.com/spectrum/community/SC/forum/3/thread/star-citizen-vr-support-experimental-release-4-6-u)

## HMD and native VR: documented, but experimental

- CIG’s 4.5 VR announcement explicitly documents native/experimental VR:
  connect a VR headset, set the preferred **OpenXR runtime** active, and
  Star Citizen detects the headset and initializes the engine; use the
  **Vulkan** renderer (D3D11 was not supported in that announcement).
  It describes VR options appearing in **Settings → Comms, FOIP, VR &
  Headtracking** when a headset is detected, and a **Theater Mode** with
  head-tracking support that projects a virtual screen using the standard
  desktop pipeline. The 4.6 update explicitly says **“Fixed CameraViewLookBehind
  not applying HMD tracking”** and discusses HMD-related head tracking. The
  context identifies HMD as the VR headset/head-mounted display, not a
  separate facial-animation feature; it does not explicitly spell out the
  acronym or enumerate HMD as a dropdown source in the older head-tracking
  guide. The 4.5 post uses `g_headtracking_hmd_*` console settings and
  describes applying VR position/rotation offsets; those are not the same as
  choosing a source in the separate Tobii/TrackIR article.
  [CIG/Silvan: 4.5 VR announcement — “Getting Started” and “VR specific settings”](https://robertsspaceindustries.com/spectrum/community/SC/forum/1/thread/star-citizen-vr-support-experimental-release);
  [CIG/Silvan: 4.6 VR update — “Bug Fixes & Stability”](https://robertsspaceindustries.com/spectrum/community/SC/forum/3/thread/star-citizen-vr-support-experimental-release-4-6-u)
- RSI’s current help-center article (updated February 10, 2026) explicitly
  calls VR **experimental** and says to enable **VR Support** per game
  environment in the **RSI Launcher → Settings → Games**. It also says
  that the launcher can disable VR mode. The 4.5 announcement originally
  described automatic detection and a headset-dependent in-game option; the
  4.6 update says the launcher switch is **off by default** and that VR must
  be turned on explicitly once that update is available. These are distinct
  stages of the rollout, not proof of any particular menu state on a
  player’s current build.
  [RSI: Enabling Virtual Reality (VR) in Star Citizen](https://support.robertsspaceindustries.com/hc/en-us/articles/38295587926295-Enabling-Virtual-Reality-VR-in-Star-Citizen);
  [CIG/Silvan: 4.6 VR update — “Launcher Update”](https://robertsspaceindustries.com/spectrum/community/SC/forum/3/thread/star-citizen-vr-support-experimental-release-4-6-u)
- RSI also documents `sys.openxr=0` as a workaround for unwanted automatic
  SteamVR startup (after disabling VR in the launcher). This is **not** an
  instruction to turn it off to enable VR, nor a promise of WiVRn
  compatibility. No official document found here names Pico 4 Enterprise,
  WiVRn or oscavmgr as supported, or promises a direct OpenXR face/gaze input
  for FOIP. The 4.6 developer post mentions a Linux-specific VR fix but is
  not a Linux support policy; RSI’s requirements article explicitly says
  **Linux and macOS are not currently supported**.
  [RSI: SteamVR Starts Automatically](https://support.robertsspaceindustries.com/hc/en-us/articles/37122828630423-SteamVR-Starts-Automatically);
  [CIG/Silvan: 4.6 VR update — January 19 edit](https://robertsspaceindustries.com/spectrum/community/SC/forum/3/thread/star-citizen-vr-support-experimental-release-4-6-u);
  [RSI: Game and Launcher Requirements](https://support.robertsspaceindustries.com/hc/en-us/articles/360000758928-Game-and-Launcher-Requirements)

## Practical interpretation / unresolved points

- **Head/camera:** yes, separate feature; the official hardware sources are
  TrackIR and Tobii, plus webcam/Faceware Freelook. Native headset tracking
  is also documented for experimental VR (including Theater Mode). The
  official text does not establish a `HMD` dropdown entry for non-VR
  head-tracking mode, nor whether it is interchangeable with TrackIR/Tobii.
  The RSI help-center search for `HMD` alone returned no articles; the
  explicit HMD tracking wording was found in the linked CIG developer post.
  [RSI search: HMD](https://support.robertsspaceindustries.com/hc/en-us/search?query=HMD);
  [CIG/Silvan: 4.6 VR update](https://robertsspaceindustries.com/spectrum/community/SC/forum/3/thread/star-citizen-vr-support-experimental-release-4-6-u)
- **Eye gaze:** Tobii is documented for gaze-assisted camera movement;
  4.6’s experimental VR eye tracking is documented specifically for the
  stereo cursor. Neither establishes that Tobii’s source or a Pico gaze
  signal drives character eye animation or is a substitute for FOIP.
  [RSI: Tobii Eye Tracker 5](https://support.robertsspaceindustries.com/hc/en-us/articles/1500000238362-Tobii-Eye-Tracker-5);
  [CIG/Silvan: 4.6 VR update](https://robertsspaceindustries.com/spectrum/community/SC/forum/3/thread/star-citizen-vr-support-experimental-release-4-6-u)
- **Face/lips:** FOIP/Faceware is separately documented; a Linux/Pico
  integration remains unverified, not a documented feature. A headset
  supplying data to an OpenXR consumer is not, by itself, proof that Star
  Citizen reads those face/gaze inputs. The project’s proposed OpenTrack
  experiment is an inference for head pose only, not an RSI-supported
  integration; native VR is a separate route to evaluate and is still
  experimental. No game menu was inspected and no runtime or headset was
  tested for this research.
  [RSI: FOIP, VOIP, and Freelook Guide](https://support.robertsspaceindustries.com/hc/en-us/articles/360009579674-FOIP-VOIP-and-Freelook-Guide);
  [RSI: Enabling Virtual Reality (VR) in Star Citizen](https://support.robertsspaceindustries.com/hc/en-us/articles/38295587926295-Enabling-Virtual-Reality-VR-in-Star-Citizen)
