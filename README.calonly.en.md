# 屏幕校色（仅校色版）

Based on [nolan2628/ZVE10-Plugin](https://github.com/nolan2628/ZVE10-Plugin).

- **Upstream**: nolan2628/ZVE10-Plugin
- **Upstream license**: GNU GPL v3
- **This project**: a modified version (derivative work) of the upstream
- **This project license**: GNU GPL v3 (see [LICENSE](LICENSE))
- **Unofficial**: not maintained by, affiliated with, or endorsed by the upstream author

## What this is

A trimmed build of Nolan ZVE10-Plugin that keeps only the rear-LCD screen calibration feature, using the `ZVP_PROFILE_CAL_ONLY` build profile. All other features (LUT/filters, WiFi, shutter sound, aspect guide, oversampling, Open Gate, cRAW, native menu touch, capture probe, zoom-lever remap) are excluded from the runtime.

## Changes from upstream

- Added `ZVP_PROFILE_CAL_ONLY` build option.
- Added a dedicated cal-only source list.
- Added a dedicated version script `cmake/zve10plugin_calonly.ver`.
- Trimmed the LVGL UI to a calibration page and a minimal settings page.
- Hardened preferences writes with atomic temp-file + fsync + rename.
- Propagated `cal.cfg` removal failure instead of ignoring it.

## Distribution

Distributed under GNU GPL v3. Any redistribution (public repo, binaries, patches) must comply with GPL v3: keep this LICENSE, mark modifications, and provide complete corresponding source. Private storage without distribution does not trigger the public obligation, but publishing or sharing does.

## Safety

- Scoped preload (`dmode=3p`), never writes `/etc/ld.so.preload`.
- SD gate, `ZVP_OFF`, `ZVP_UNINSTALL`.
- Boot guard trips after two failed boots.
- ABI / GLIBC verification.

## Build

```bash
cmake -S . -B build-arm-cal \
  -DCMAKE_TOOLCHAIN_FILE=cmake/zve10_arm_soft.cmake \
  -DZVP_PROFILE_CAL_ONLY=ON
cmake --build build-arm-cal -j
python tools/verify_elf_abi.py build-arm-cal/libzve10plugin.so
```
