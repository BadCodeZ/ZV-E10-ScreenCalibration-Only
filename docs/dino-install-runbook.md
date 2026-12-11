# dino LUT + Mods（exposure/5G）安装 Runbook

> 目标：在已装「屏幕校色仅校色版」的 ZV-E10（2.02）上叠加 dino Custom LUT 与 ZV-E10-Mods。
> 状态：**全部离线准备已完成，等待相机连接**。尚未对相机做任何写入。

## 0. 已完成的离线准备

| 项目 | 证据 |
| --- | --- |
| `zv-e10-toolkit` 克隆 | `ZVE10研究/zv-e10-toolkit` |
| Sony-PMCA-RE 固定提交 | `a82f5baaa8e9c3d9f28f94699e860fb2e48cc8e0` |
| toolkit Python 依赖 | 全部装入 `toolchain/venv` |
| toolkit 服务端自检 | `SELFTEST_PASS: 26 checks` |
| dino LUT 六件套校验 | `read_payloads` 通过，generation `2c48a4e2375b2ccfc375a4a8` |
| dino Mods 产物校验 | 26,564 B，SHA-256 `f0dd7054…31b9` 与清单一致 |
| 三阶段配置 | `toolkit-sessions/zvm-stage{1,2,3}-*.cfg` |

## 1. 固定参数

```text
SESSION_DIR   = D:\DSHworkplace\ZVE10研究\toolkit-sessions\cal-lut-install
CLIENT        = D:\DSHworkplace\ZVE10研究\zv-e10-toolkit\linux\host\zve10_terminal_client.py
PMCA          = D:\DSHworkplace\ZVE10研究\zv-e10-toolkit\linux\vendor\Sony-PMCA-RE
PYTHON        = D:\DSHworkplace\ZVE10研究\toolchain\venv\Scripts\python.exe
LUT_REPO      = D:\DSHworkplace\ZVE10研究\dino2048-ZV-E10-Custom-LUT
MODS_REPO     = D:\DSHworkplace\ZVE10研究\dino2048-ZV-E10-Mods
```

## 2. 启动会话（相机连上后）

```powershell
$env:PYTHONPATH = "D:\DSHworkplace\ZVE10研究\zv-e10-toolkit\linux\vendor\Sony-PMCA-RE"
& "D:\DSHworkplace\ZVE10研究\toolchain\venv\Scripts\python.exe" -B `
  "D:\DSHworkplace\ZVE10研究\zv-e10-toolkit\linux\host\zve10_terminal_server.py" serve `
  --backend terminal --firmware 2.02 --driver libusb `
  --session-dir "D:\DSHworkplace\ZVE10研究\toolkit-sessions\cal-lut-install" `
  --idle-timeout 3600 --owner-authorized-write
```

- 必须等 `state.json` 显示 `"state": "ready"`、`"write_mode": true`、`"backend": "terminal"`、`"firmware": "2.02"`。
- 无相机时报 `no authenticated camera callback`，属预期。

## 3. 只读基线核对

用客户端执行（严格单条串行）：

```text
cat /version.txt
cat /etc/ld.so.preload
cat /setting/mode/dmode
cat /setting/mode/preload
ls -la /setting/zvc
ls -la /setting/zvm
```

预期当前：`version=30110_05.2025031501`、`dmode=3p`、`preload=/usr/tool/libmcheckb.so:/log/libzve10plugin.so`、`/setting/zvc` 仅 `cal.cfg`。

## 4. 写入前备份

1. 用现有 camtool 通道做一次当前状态全量分区备份（已有 18 分区基线，此处为叠加前快照）。
2. 保存 `/setting/zvc/*`、`/setting/mode/*`、`/setting/kemco.txt`、`/etc/ld.so.preload` 原文。

## 5. 阶段一：只装 dino Custom LUT

```powershell
& $PYTHON -B "$LUT_REPO\tools\install.py" `
  --session-dir "$SESSION_DIR" `
  --toolkit-client "$CLIENT" `
  --python $PYTHON
```

验收：
- 六件套写入 `/setting/zvc/`，MD5 读回一致。
- `/etc/ld.so.preload` 出现 `/setting/zvc/libzvc_preload.so`，且保留原有行。
- 冷启动（`image_drop` → 拔 USB → 关机 → 拔电池 15 秒 → 开机 → 插回）。
- 主菜单出现第 7 个「自定义」标签，滤镜可选、取景生效。

## 6. 阶段二：装 dino Mods（双关闭）

```powershell
& $PYTHON -B "$MODS_REPO\tools\install.py" install `
  --session-dir "$SESSION_DIR" `
  --toolkit-client "$CLIENT" `
  --python $PYTHON `
  --config "D:\DSHworkplace\ZVE10研究\toolkit-sessions\zvm-stage1-both-off.cfg"
```

验收：冷启动后 dino LUT 与校色版均正常，无异常。

## 7. 阶段三：开启 exposure

```powershell
& $PYTHON -B "$MODS_REPO\tools\install.py" install `
  --session-dir "$SESSION_DIR" --toolkit-client "$CLIENT" --python $PYTHON `
  --config "D:\DSHworkplace\ZVE10研究\toolkit-sessions\zvm-stage2-exposure.cfg"
```

验收：曝光页出现 Min SS 等新增项，且不影响滤镜与校色。

## 8. 阶段四：开启 5GHz

```powershell
& $PYTHON -B "$MODS_REPO\tools\install.py" install `
  --session-dir "$SESSION_DIR" --toolkit-client "$CLIENT" --python $PYTHON `
  --config "D:\DSHworkplace\ZVE10研究\toolkit-sessions\zvm-stage3-wifi5g.cfg"
```

验收：网络菜单出现 2.4G/5G 频段切换；Nolan 校色版不触碰 WiFi。

## 9. 收尾

- 关闭会话（客户端 `close`），等 `state=closed`。
- 再冷启动一次做最终验收。
- 记录 `/etc/ld.so.preload` 三行并存、`/setting/zvc` 与 `/setting/zvm` 文件清单。

## 10. 红线

- 不写 `/usr`、不写 Sony Backup（5G 由 dino Mods 内存伪造 Backup_read）。
- 不写 eMMC/WBI，不用 `ud_wbi_drop.elf`。
- 不并发 USB 命令。
- preload 只追加独占行，不覆盖他人行。
- 异常立即停止、保留现场。
