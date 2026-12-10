---
name: zve10-plugin-install
description: >-
  第一代 Sony ZV-E10「屏幕校色（仅校色版）」的自动化安装、ARM 构建/ABI 校验、
  USB staging、preload 启用、冷启动持久化、日志诊断与彻底恢复 Skill。
  当用户要求把本裁剪版安装、部署、构建、校验、排错或卸载到其 ZV-E10 时使用。
---

# ZV-E10 屏幕校色（仅校色版）安装与运维 Skill

本 Skill 指导 AI Agent 将「屏幕校色（仅校色版）」安全地构建、校验、推送并启用到一台
**第一代 Sony ZV-E10（`ILCE-ZV-E10`）**，或在需要时恢复原厂。

> 本 Skill 沿用上游 nolan2628/ZVE10-Plugin 的安装工具链与安全红线，只针对本裁剪版调整构建产物选择。
> 上游：https://github.com/nolan2628/ZVE10-Plugin （GPL-3.0）。本版本非官方、非上游维护。

---

## 1. 前置检查（缺一不可）

1. **机型与固件**：仅一代 ZV-E10；当前实机验证固件为 **2.02（`/version.txt` = `30110_05.2025031501`）**，2.03（`30110_06.2026060501`）沿用上游支持范围。旧固件先官方升级。
2. **USB 与驱动**：相机插卡开机，`设置 → USB 连接模式 → 大容量存储`，数据线直连主机。
   - Windows 需给 **`054C:0D95`（MSC）** 与 **`054C:0336`（服务模式）** 分别用 Zadig 安装 `libusbK`。
   - 出现「请检查所连接的设备」属正常现象，**切勿拔线**。
3. **宿主机依赖**：`uv`（或等价 Python 环境）、`pyusb`、`libusb-package`、`pycryptodomex`；源码构建需 `cmake` 与 ARM soft-float 工具链；本仓库 `third_party/camtool` 与 `third_party/pmca` 子模块需就位。

---

## 2. 必须遵守的安全红线

1. **严禁并发 USB / camtool**：同一时刻只跑一个 `probe_zve10_runtime.py` 或 `cam.py`，推送/启用/重启/读日志严格串行。
2. **推送前必须校验 ELF ABI**：`tools/verify_elf_abi.py` 必须输出通过（裸板仅支持 ARMv7 soft-float EABI5 且 `<= GLIBC_2.11.2`）。
3. **禁止直接覆写已映射文件、禁止 0xff01 直写 2.03、禁止向 `/tmp/jiritsu/libJit.so` 写插件**；必须用 `--stage-tmp`。
4. **先体检再启用**：首次启用前必须 `--check`，确认通道正常且原厂基线字节通过（`libNetService.so@416440 = 90 b5 95 b0`，`CautionConfig.so@14121188 = 20`）。
5. **严禁手改 `/setting/kemco.txt`**：冷/暖启动只允许 `--enable-coldboot` / `--restore-warmboot`。
6. **禁止制作一键安装包**：本版本与上游一致，禁止封装为绕过前置体检的一键/无人值守安装器。

---

## 3. 本裁剪版的构建产物选择

本版本只有一个构建配置：`ZVP_PROFILE_CAL_ONLY=ON`。产物应放在 `build-arm/libzve10plugin.so`，安装脚本 `--stage-tmp` 会自动优先选择该路径。

```bash
cmake -S . -B build-arm \
  -DCMAKE_TOOLCHAIN_FILE=cmake/zve10_arm_soft.cmake \
  -DZVP_PROFILE_CAL_ONLY=ON \
  -DCMAKE_BUILD_TYPE=Release
cmake --build build-arm -j
python tools/verify_elf_abi.py build-arm/libzve10plugin.so
```

若使用已验证预编译产物，可将其放到 `build-arm/libzve10plugin.so` 后再 `--stage-tmp`。

> 说明：本版本无中英文双版本差异，`--lang` 参数对产物选择无实际影响；仍可传 `--lang zh` 以兼容脚本。

---

## 4. 标准安装流程（严格按顺序）

### Step 1：只读体检

```powershell
uv run python tools/probe_zve10_runtime.py --check
```

核对：机型/固件、`preload=`、基线字节 `90 b5 95 b0` / `20`、`ssboot_state`、`warm.mode`。

### Step 1.5：写入前全量备份（本版本要求）

- 用 camtool 做全量分区备份并核对哈希：

```powershell
python third_party/camtool/cam.py backup --all
```

- 保存 `/etc/ld.so.preload`（可能不存在）、`/setting/mode/dmode`、`/setting/mode/preload`、`/setting/kemco.txt`、`/setting/zvc/`、`/setting/zvp/`、`/tmp/zvp_boot_guard` 原文。
- 备份不可用不得继续。

### Step 2：推送产物到 `/log`

```powershell
uv run python tools/probe_zve10_runtime.py --lang zh --stage-tmp
```

确认输出含 `已安全写入 /log/libzve10plugin.so`，并核对机端 md5 与本地一致。

### Step 3：启用 scoped preload

```powershell
uv run python tools/probe_zve10_runtime.py --enable-preload
```

应为 `dmode=3p`、`preload=/usr/tool/libmcheckb.so:/log/libzve10plugin.so`。

### Step 4：开启冷启动持久化（零售机 2.02/2.03 必做）

```powershell
uv run python tools/probe_zve10_runtime.py --enable-coldboot
```

自动备份 `kemco.txt`，仅改 1 字节 `warm.mode=2 -> 0` 并 SHA-256 回读。

### Step 5：真正冷启动（关键）

上游的 `--reboot` 软重启在部分机器上仍会恢复 WBI 快照，插件不会加载。**本版本验证通过的冷启动方式：**

1. 写入一次 `image_drop`：`echo 1 > /sys/power/image_drop`
2. **先拔 USB 数据线**（否则 USB 供电会让相机不断电）
3. 相机电源键正常关机，屏幕全黑、指示灯全灭
4. 取出电池，等 **15 秒**
5. 装回电池，开机（无 USB）
6. 插回 USB 数据线

判据：`/proc/ssboot/state = idle`、`uptime` 很小、`pidof im.elf` 变化、`cmdline` 含 `warm.mode=0`。

### Step 6：验证加载

```powershell
uv run python tools/probe_zve10_runtime.py --preload-status
uv run python tools/probe_zve10_runtime.py --logs
```

成功日志应包含：

- `卡控门禁放行: ALLOW`
- `[cal] boot activate rc=0 ...`
- `GEN_CacheInsImg 640x480 RGBA4444 画布初始化完成`
- `cal-only UI主线程激活成功`
- `开机看门狗已解除: 稳定运行 5000ms`

随后按相机 **C1** 打开校色菜单验证。

---

## 5. 功能验收

- C1 菜单：左侧「校色 / 设置」两页。
- 校色开关、6 档亮度、8 项参数、预设、原色对比、复位。
- 息屏/电源循环后校色保留。
- 确认 JPEG/RAW/录像文件不随校色开关变化（校色只作用于机背 LCD）。

---

## 6. 禁用与卸载

- **临时禁用**：SD 卡根目录放空文件 `ZVP_OFF`，冷启动一次；门禁日志应为 `DISABLED_KILL_FILE`。
- **彻底卸载**：SD 卡根目录放空文件 `ZVP_UNINSTALL`，冷启动一次；应恢复 `dmode=3`、清空 `preload`、删 `cal.cfg`、`/tmp/zvp_boot_guard`、`/log/libzve10plugin.so`，日志应为 `DISABLED_UNINSTALL`。
- **USB 卸载**：

```powershell
uv run python tools/probe_zve10_runtime.py --uninstall
# 如曾启用冷启动，恢复原厂暖启动：
uv run python tools/probe_zve10_runtime.py --restore-warmboot
uv run python tools/probe_zve10_runtime.py --reboot
```

- **重置看门狗计数**（排查熔断后）：`--reset-boot-guard`，随后重新 `--enable-preload`。

---

## 7. 故障排查

- **`NO_LOG` / 不加载**：多为 `ssboot_state=snapshot`，执行 Step 5 真冷启动。
- **`--check` 报找不到设备/超时**：确认 `0D95`、`0336` 都装了 `libusbK`；相机停在 `0994`（PC 遥控）时先切回大容量存储。
- **看门狗熔断**（日志含 `开机看门狗自熔断`）：排查异常后 `--reset-boot-guard` 再 `--enable-preload`。
- **门禁拦截**：`DISABLED_NO_CARD` 插卡；`DISABLED_KILL_FILE` 删 `ZVP_OFF`。
- **严禁写 `/etc/ld.so.preload`**：本版本仅用 `dmode=3p` scoped preload。

---

## 8. 已知限制

- 仅保留屏幕校色，不含滤镜 / WiFi / 快门音 / 纵横比 / 超采 / 片门 / cRAW / 原生触控 / 探针 / 拨杆。
- 未与 dino Custom LUT 联合验证；如需共存，先分别验证再叠加，参见项目内共存分析。
- 真机验证固件为 2.02；2.03 沿用上游范围但本版本未单独实机复核。
