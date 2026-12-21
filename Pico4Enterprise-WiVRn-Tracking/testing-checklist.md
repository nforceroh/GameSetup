# Testing checklist

## 1. Baseline WiVRn

- [x] Confirm Fedora 45 package and dashboard are installed.
- [ ] Confirm the headset client and PC server versions match.
- [x] Connect the Pico 4 Enterprise.
- [x] Run a basic OpenXR application.

## 2. Enable tracking

- [ ] Enable eye tracking in the WiVRn headset app.
- [ ] Enable face/lip tracking if available.
- [ ] Grant the requested Android permissions.
- [ ] Reconnect the headset after changing permissions.

## 3. Validate on the PC

- [x] Install/build `oscavmgr`.
- [x] Run its OpenXR tracking path.
- [x] Confirm gaze direction changes.
- [x] Confirm blinking/eye openness changes.
- [x] Confirm mouth/lip expressions change.
- [ ] Note missing or unstable blendshapes.

## 4. Try Star Citizen head pose

- [ ] Install/configure OpenTrack.
- [ ] Select an OpenXR/OpenVR pose input if available.
- [ ] Select a Wine/FreeTrack/TrackIR-compatible output.
- [ ] Test in a safe Star Citizen flight session.
- [ ] Keep face and eye expression testing separate from head-pose testing.

## 5. Native Star Citizen eye tracking

- [x] Confirm the Pico eye gaze works in Star Citizen.
- [ ] Calibrate the in-game stereo cursor for reliable accuracy.
- [ ] Confirm whether native Star Citizen facial animation is available.

## Notes

Record WiVRn version, headset firmware, OpenXR runtime, and any logs for each
test. Pico tracking support uses an unpublished Pico interface, so these
details matter when comparing results.

### Initial inventory and smoke test (2026-12-21)

- Fedora 45; `wivrn` and `wivrn-dashboard` are both installed at
  `26.11-3.fc45`. `wivrn.service` is enabled and running; the dashboard was
  also running. `wivrn-server --version` reports `26.11`.
- The Pico 4 Enterprise is visible over USB (`2d40:00b7`), and
  `wivrnctl list-paired` lists `Pico A8110` (last connection 21 hours before
  inspection). `adb devices -l` returned no devices, so headset authorization
  and firmware could not be queried. The headset client version is unknown.
  At 10:52 EST, WiVRn logged `Client connected` and reached
  `XR_SESSION_STATE_FOCUSED`; the headset was connected again for the
  successful `xrgears` test.
- `openxr`/`openxr-libs` are installed at `1.1.65-1.fc45`. The user-selected
  OpenXR runtime is Monado (`~/.config/openxr/1/active_runtime.json`), and
  `openxr_runtime_list_json` failed because the Monado service was not running.
  WiVRn's runtime manifest is available at
  `/usr/share/openxr/1/openxr_wivrn.json`; it can be selected per command
  without changing the default.
- `hello_xr` (from `openxr`) and `xrgears` (`1.0.1-9.20260906git51ef6c7`)
  are already installed. An initial `hello_xr` attempt, before the headset
  reconnected, timed out after 18 seconds without output. After reconnecting,
  the user confirmed that `xrgears` worked in the headset with the WiVRn
  runtime selected explicitly:

  ```bash
  XR_RUNTIME_JSON=/usr/share/openxr/1/openxr_wivrn.json xrgears
  journalctl --user -u wivrn.service -n 50 --no-pager
  ```

- `oscavmgr` and `opentrack` were not found in `PATH` or in the configured
  Fedora repositories. Rust/Cargo, CMake, Ninja, GCC C++, and `openxr-devel`
  are already installed. The user downloaded `oscavmgr` to `~/Downloads`
  and ran it as `oscavmgr openxr`. The public latest release is `v26.8.0`.
  The process was confirmed running at 10:56 EST; WiVRn logged
  `ext_eye_gaze_interaction_enabled: true`,
  `fb_face_tracking2_enabled: true`, and `htc_facial_tracking_enabled: true`
  for that client. This confirms the requested tracking extensions, not that
  live values change. `opentrack` still needs installation.
- Wine `11.23-1.fc45` is installed. `openxr-explorer` is available from Fedora
  but not installed; it is optional, not required for the basic smoke test.

### Capture tracking values without watching the screen

Stop the existing `oscavmgr` with `Ctrl+C`, then run this in a terminal
before putting the headset back on:

```bash
set -o pipefail
XR_RUNTIME_JSON=/usr/share/openxr/1/openxr_wivrn.json \
  RUST_LOG=trace ~/Downloads/oscavmgr openxr 2>&1 |
  grep --line-buffered -E 'Sending tracking /tracking/eye/(LeftRightPitchYaw|EyesClosedAmount)|Sending parameter FT/v2/(EyeLidLeft|EyeLidRight|JawOpen)' |
  tee /tmp/pico-tracking.log
```

Look left and right, blink, and open and close your mouth for about 10 seconds.
Take the headset off and inspect the captured values:

```bash
tail -n 50 /tmp/pico-tracking.log
```

`LeftRightPitchYaw` contains gaze pitch/yaw for each eye. `EyeLidLeft` and
`EyeLidRight` show eye openness; `JawOpen` shows jaw movement. Face parameters
are emitted when they change, so a steady state can produce no new face lines.
Press `Ctrl+C` in the capture terminal when done. The status ticker alone
does not prove that individual expressions change.

First capture (2026-12-21): `JawOpen` changed from `0.16134134` to
`0.008372219`, confirming jaw movement reached the PC; individual lip
expressions are not yet verified. `EyeLidLeft` and `EyeLidRight` varied only
between about `0.736` and `0.753`, not enough to confirm a blink. Gaze samples
were effectively zero and unchanged, but only appeared starting when WiVRn
logged `Socket shutdown, Session paused`; this is not a valid gaze test
while the headset is active. Retest gaze and blinking with the headset
connected and on, and stop the capture afterward to avoid growing the log.

Second capture (2026-12-21, 11:39 EST): the rerun started while WiVRn was
connected and focused, and produced 4,113 gaze samples with 2,918 distinct
values. Pitch ranged from `-28.76` to `32.09` degrees and yaw from `-31.50`
to `30.64` degrees; the left and right values matched. Both eye-openness
values reached `0.0` (closed) and about `0.89–0.91` (open), confirming
blinking/eye openness. `JawOpen` ranged from `0.008` to `0.826`. The client
disconnected at 11:39:46, after the active tracking samples. Individual lip
expressions and other blendshapes were not tested.

Star Citizen LIVE `5.0.205.33738` detected the Pico through WiVRn `26.11`.
The user confirmed eye tracking works in Star Citizen but is highly inaccurate.
The 2026-12-21 `Game.log` also says `g_vr_cursorUseEyeTracking` is **not
whitelisted** in `user.cfg`: startup ignored the attempted change from `0` to
`1`. This does not contradict the user's working test; it means the config
file alone cannot be relied on to enable it. Check or set it in the in-game
console after launch. CIG documents `r_StereoEyeTrackingCalibrationX`,
`r_StereoEyeTrackingCalibrationY`, `r_StereoEyeTrackingDeadzone`, and
`r_StereoEyeTrackingSmoothing` for tuning the experimental stereo cursor;
the current defaults and suitable Pico values are not verified.
