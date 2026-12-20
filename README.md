# Driftz

![Driftz](docs/screenshots/driftz.png)

A stereo memory effect for standalone MPCs, by GreasyCratez. Play a short chord on **Pink Horizon**, leave a bar of space and turn up Blur as the echoes overlap. Switch Record off to keep playing dry over the decaying memory. Raise Feedback toward 100% to extend the tail. Above 100% the sound can swell, so start with Output low.

## One page

Drag the pedal knobs, or use the four vertical Q-Link columns below them. The lower deck shows current values. Tap Record or Reverse to toggle. Tap Erase once to clear the whole memory. The A/B indicator changes on every erase. Drag the HPF and LPF switches vertically to select one of four positions. Their lamps show the selection in binary.

| Column | Top to bottom | What changes |
|---|---|---|
| Levels | Input, Output, Mix, Feedback | Record gain, final trim, dry/wet blend, regeneration |
| Memory | Engine, Time, Blur, Drift | Algorithm, length scale, crossfeed/diffusion/grain scatter, asynchronous pitch and stereo motion |
| Colour | Drive, Sup/Com, HPF, LPF | Saturation, negative for input-driven suppression or positive for wet compression, low cut off/80/250/700 Hz, high cut off/8/4/1.6 kHz |
| Performance | Width, Record, Reverse, Erase | Wet stereo spread, admit new audio, overlapping backward playback, clear on either edge |

## Selector

* Duo has two shifting lines with longest times of 2.5, 9.5 and 22 seconds.
* Quad has four shifting lines with longest times of 2.5, 8.5 and 11.5 seconds.
* Hall I–III spread the input through short allpasses into eight modulated feedback paths with increasing lengths.
* Grain I–III use overlapping windows of up to 64, 161 and 343 ms. Set Blur above zero to scatter the read positions. The largest adds two more streams.

At Time 100% and Drift zero, tap lengths are prime sample counts at 44.1 kHz. Time goes down to 5%. Moving Time bends pitch. The 44.7 seconds of memory are divided among active paths at rates up to 96 kHz. Higher rates shorten the available history. Changing Engine fades and clears memory. Saving a project stores controls, not recorded audio. Record off still allows feedback to circulate. Reverse uses crossfaded windows. Erase clears all lines together. No selective erase, independent line reversal, clock sync or MIDI.

Six programs include Pink Horizon, Long Division, Four Corners, Rose Cathedral, Glass Orchard and Backscatter. The 36-second demo in docs starts dry, then plays Pink Horizon at 4 s, Four Corners at 12 s, Rose Cathedral at 20 s and Backscatter at 28 s.

## Installation

Copy the entire GreasyCratez - VST - Driftz folder to VST2 Plugins on your drive. Use MPC OS 3.10.1 or newer and enable Preferences → Enhancements (Beta) → Enable Enhancements and External Plugin Support. Load as an external insert effect.

MPC Sample Knob FX requires firmware 1.4.0 or newer. Use SD Card Access mode to copy the same folder to VST2 Plugins on the microSD. Enable MIDI Config → Dev Enhancements (Beta) → Custom Plug-In Support. Knobs are Engine, Feedback, Mix. Shift gives Blur, Drift, Reverse. No touchscreen skin on Sample.

## Build and checks

Run python tools/build_all.py in this SDK checkout. The checked-in Blender plate can be regenerated with Blender 5.1 in background mode using tools/render.py. The desk and mini knobs come from GreasyCratez Prismz and Swellz. tools/demo.py needs NumPy and SciPy on Windows.

## Status

0.1.0, tested on an MPC Key 61 (MPC OS 3.11.0.12, 2026-12-20; see `tested.json`). Passed on the PC: DSP tests, host
simulator at 32, 128 and 512 frames, 32-bit and 64-bit MPC builds validated, preset-pick check, logo check and the SDK's
UI preview. The tape reserves 17.2 MB per instance. The default host test averaged under 1% of one PC core; Hall and
Reverse use more. CPU on an MPC has not been measured. The Linux sanitizer script (`tools/check_linux.sh`) does not pass yet: g++ rejects the test build with `-Werror=subobject-linkage` (types in an anonymous namespace used by the plugin class), so there is no Linux claim for this release. Not verified: the response above about 20 kHz and any claim of
sonic equivalence to other units. This is an original design from published descriptions of memory-delay pedals and
their timing ranges; no firmware or third-party DSP was used.

## Contact

Found a bug? Open an issue here with the plugin version, your MPC model and MPC OS version.
Anything else: [support@greasy.wtf](mailto:support@greasy.wtf). New releases and announcements:
[Discord](https://greasy.wtf/discord).
All GreasyCratez plugins: [greasy.wtf/cratez](https://greasy.wtf/cratez).

## Licence

MIT, Copyright (c) 2026 GreasyCratez. Original DSP. Bundled fonts retain their licences in tools/fonts.

## Changes

* **0.1.0** (2026-12-20): First release: twelve engines on a shared 44.7 s tape, one page with the Q-Link columns, six programs.
