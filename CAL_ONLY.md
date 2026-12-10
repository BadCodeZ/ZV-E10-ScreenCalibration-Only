# ZVP_PROFILE_CAL_ONLY

This build profile keeps only Nolan's VPH panel screen-calibration feature and the minimum runtime/UI/safety scaffolding required to operate it.

## Preserved

- Gen-1 Sony ZV-E10 `im.elf` target check.
- SD-card gate, `ZVP_OFF`, and `ZVP_UNINSTALL`.
- `dmode=3p` scoped preload through `/setting/mode/dmode` and `/setting/mode/preload`.
- Boot guard: two failed boots trip the fuse; five stable seconds mark healthy.
- ARM32 EABI5 soft-float, GLIBC <= 2.11.2, `libdl.so.2` stub, and `verify_elf_abi.py`.
- VPH calibration engine, factory baseline capture, `cal.cfg` CRC/version checks, dirty-slot trigger order, settle reapply, wake reapply, and shutdown reset.
- Power-quiescing and bypass behavior.
- C1 menu, touch/key navigation, 180-degree flip handling, calibration page, and a minimal settings page.

## Removed from the active cal-only path

- Wi-Fi initialization, polling, recovery, and Backup access.
- Nolan LUT, palette, LIRO/ISP hooks, YAP grain, and DCV black-mist modes.
- Shutter sound, aspect overlay, hires supersampling, Open Gate, cRAW, native-menu touch, capture probe, and zoom-lever remapping.
- Non-calibration UI pages and floating widgets.

The full source files remain in the tree for a low-risk first profile. Unused code is expected to be removed by linker section GC where possible; this profile is not yet a binary-level minimal rewrite.

## Build

```bash
cmake -S . -B build-arm-cal \
  -DCMAKE_TOOLCHAIN_FILE=cmake/zve10_arm_soft.cmake \
  -DZVP_PROFILE_CAL_ONLY=ON

cmake --build build-arm-cal -j

uv run --with pyelftools python tools/verify_elf_abi.py \
  build-arm-cal/libzve10plugin.so

python tools/audit_calonly_profile.py --json calonly-static-audit.json
```

The static audit is a source-level guard only. Compilation, ELF/ABI verification, and on-camera validation remain mandatory.

## Validated candidate

A GCC soft-float candidate was built with Arm GNU Toolchain 14.2.Rel1 and a legacy CodeSourcery 2009q1 glibc 2.8 sysroot:

- Artifact: `artifacts/libzve10plugin-calonly-gcc.so`
- Size: 921036 bytes
- SHA-256: `64badff762c4b63996d1cd633ec8cef6fc844abfb6a630e7b19c7d7d6e19658e`
- `verify_elf_abi.py`: pass
- Dynamic exports: 107; forbidden exports: 0; allowlist violations: 0
- Static cal-only audit: pass
- Offline logic tests: 16/16 pass
- Patch clean-apply check: pass

The GCC full-profile build has a pre-existing legacy-sysroot header limitation (`MNT_DETACH` undeclared in `zvp_native_bridge.c`). The same failure reproduces on the unmodified baseline. The patched full-profile build therefore was also validated with the Zig fallback and passed.

## Camera validation checklist

1. No SD card: stock behavior.
2. `ZVP_OFF`: calibration disabled.
3. `ZVP_UNINSTALL`: scoped preload restored and only `cal.cfg` removed.
4. Boot guard: after two failed boots, `dmode=3` and empty preload.
5. Calibration toggle, six brightness levels, eight parameters, presets, compare, and reset.
6. Screen-off/power-cycle reapply.
7. Cold-boot restore from `cal.cfg`.
8. With dino Custom LUT: LUT OFF/ON x calibration OFF/ON matrix; JPEG/RAW/video files must remain unaffected by panel calibration.
9. With dino Mods: no Nolan Wi-Fi Backup reads/writes; exposure menu remains functional.
