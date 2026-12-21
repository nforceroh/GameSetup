# Pico 4 Enterprise tracking with WiVRn

Research and test notes for using the Pico 4 Enterprise eye and face tracking
features from Fedora Linux through WiVRn.

**Status:** WiVRn has upstream Pico tracking support. Eye gaze and face data
can be exposed to Linux OpenXR applications, but Star Citizen does not
document an OpenXR face-tracking input.

## What is supported

WiVRn's Android client contains Pico-specific support that:

- starts Pico eye/face tracking;
- reads Pico face blendshapes;
- maps them to an `XR_FB_face_tracking2`-style representation;
- exposes eye gaze through OpenXR.

The Pico interface used for face tracking is unpublished, and WiVRn's mapping
does not cover every Pico expression. Firmware changes may therefore affect
compatibility.

Sources:

- [WiVRn README](https://github.com/WiVRn/WiVRn/blob/master/README.md)
- [WiVRn face-tracker selection](https://github.com/WiVRn/WiVRn/blob/master/client/xr/face_tracker.cpp)
- [WiVRn Pico tracker](https://github.com/WiVRn/WiVRn/blob/master/client/xr/pico_face_tracker.cpp)
- [WiVRn Pico tracking definitions](https://github.com/WiVRn/WiVRn/blob/master/common/xr/pico_eye_types.h)
- [OpenXR eye-gaze extension](https://registry.khronos.org/OpenXR/specs/1.0/html/xrspec.html#XR_EXT_eye_gaze_interaction)
- [OpenXR face-tracking extension](https://registry.khronos.org/OpenXR/specs/1.0/html/xrspec.html#XR_FB_face_tracking)

## Fedora setup

Install or verify the Fedora package:

```bash
sudo dnf install wivrn
dnf info wivrn
```

Start the dashboard/server:

```bash
wivrn-dashboard
```

The WiVRn server and headset client must use matching protocol versions. In
the headset app, enable:

- eye tracking;
- face/lip tracking, if shown;
- all requested tracking permissions.

Connect the headset and confirm that a normal OpenXR application works before
testing tracking data.

## Tracking-data test

[`oscavmgr`](https://github.com/galister/oscavmgr) supports Pico 4 Enterprise
and can read OpenXR gaze/face data through WiVRn. It is intended mainly for
OSC consumers such as VRChat and Resonite, but is useful as a first
end-to-end validation that tracking data reaches the PC.

Project: <https://github.com/galister/oscavmgr>

The first test target is:

```text
Pico 4 Enterprise -> WiVRn -> OpenXR -> oscavmgr
```

Record whether gaze direction, eye openness, mouth movement, and other
available expressions change when tested.

## Star Citizen integration

Star Citizen documents TrackIR, Tobii, and webcam Faceware/FOIP inputs. It
does not document consuming OpenXR eye-gaze or face blendshape data directly.
Therefore:

- **Head pose:** worth testing through an OpenTrack bridge.
- **Eye gaze:** may require translating gaze into a Tobii-like or mouse/input
  protocol.
- **Face/lip expressions:** no ready-made Linux-to-Star-Citizen adapter was
  found; a custom bridge would likely be required.

Possible head-pose experiment:

```text
WiVRn/OpenXR -> OpenTrack -> Wine/FreeTrack or TrackIR-compatible output -> Star Citizen
```

This is experimental. Star Citizen is not officially supported on Linux, and
the complete bridge has not been validated.

Relevant projects and references:

- [OpenTrack](https://github.com/opentrack/opentrack)
- [VRCFaceTracking ALXR modules](https://github.com/Korejan/VRCFT-ALXR-Modules)
- [RSI FOIP/VOIP/Faceware troubleshooting](https://support.robertsspaceindustries.com/hc/en-us/articles/360033246154-Troubleshooting-FOIP-VOIP-and-Faceware)
- [RSI Tobii Eye Tracker 5 support](https://support.robertsspaceindustries.com/hc/en-us/articles/1500000238362-Tobii-Eye-Tracker-5)

## Current conclusion

The most useful first milestone is not Star Citizen itself: verify that
WiVRn exposes the Pico tracking data to a desktop OpenXR consumer. Once that
works, head-pose forwarding through OpenTrack is the lowest-risk Star Citizen
experiment. Face animation should be treated as a separate custom-integration
project.
