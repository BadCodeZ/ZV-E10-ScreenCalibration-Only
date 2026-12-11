# dino LUT + Mods（exposure/5G）安装 Runbook

> 目标：在已装「屏幕校色仅校色版」的 ZV-E10（2.02）上叠加 dino Custom LUT 与 ZV-E10-Mods。
> 本文件使用占位符，不含任何特定机器的绝对路径。执行前先按第 1 节填入自己的路径。

## 1. 参数（按本机实际情况填写）

先在工作区的 PowerShell 会话里设置这些变量，后续命令都引用它们：

```powershell
# 你的工作区根目录，任意路径均可
$WORKSPACE = "<你的工作区根目录>"          # 例如 D:\work

$PYTHON     = Join-Path $WORKSPACE "toolchain\venv\Scripts\python.exe"
$TOOLKIT    = Join-Path $WORKSPACE "zv-e10-toolkit\linux"
$CLIENT     = Join-Path $TOOLKIT "host\zve10_terminal_client.py"
$SERVER     = Join-Path $TOOLKIT "host\zve10_terminal_server.py"
$PMCA       = Join-Path $TOOLKIT "vendor\Sony-PMCA-RE"
$LUT_REPO   = Join-Path $WORKSPACE "dino2048-ZV-E10-Custom-LUT"
$MODS_REPO  = Join-Path $WORKSPACE "dino2048-ZV-E10-Mods"
$SESSION    = Join-Path $WORKSPACE "toolkit-sessions\cal-lut-install"
$CFG_STAGE1 = Join-Path $WORKSPACE "toolkit-sessions\zvm-stage1-both-off.cfg"
$CFG_STAGE2 = Join-Path $WORKSPACE "toolkit-sessions\zvm-stage2-exposure.cfg"
$CFG_STAGE3 = Join-Path $WORKSPACE "toolkit-sessions\zvm-stage3-wifi5g.cfg"

$env:PYTHONPATH = $PMCA
```

三份配置内容：

| 阶段 | exposure | wifi_5g |
| --- | --- | --- |
| `zvm-stage1-both-off.cfg` | 0 | 0 |
| `zvm-stage2-exposure.cfg` | 1 | 0 |
| `zvm-stage3-wifi5g.cfg` | 1 | 1 |

其余字段 `wifi_b=2`、`wifi_c=22` 保持不变。

## 2. 启动会话（相机连上后）

```powershell
& $PYTHON -B $SERVER serve `
  --backend terminal --firmware 2.02 --driver libusb `
  --session-dir $SESSION `
  --idle-timeout 3600 --owner-authorized-write
```

- 必须等 `$SESSION\state.json` 显示 `"state": "ready"`、`"write_mode": true`、`"backend": "terminal"`、`"firmware": "2.02"`。
- 无相机时报 `no authenticated camera callback`，属预期。

## 3. 只读基线核对

用客户端逐条执行（严格串行，命令保持简单，不要用 `$(...)` 命令替换）：

```text
cat /version.txt
cat /etc/ld.so.preload
cat /setting/mode/dmode
cat /setting/mode/preload
ls -la /setting/zvc
ls -la /setting/zvm
```

预期：`version=30110_05.2025031501`、`dmode=3p`、`preload` 指向校色版、`/setting/zvc` 仅 `cal.cfg`、`/setting/zvm` 不存在。

## 4. 写入前备份

1. 用 camtool 通道做一次当前状态全量分区备份。
2. 保存 `/setting/zvc/*`、`/setting/mode/*`、`/setting/kemco.txt`、`/etc/ld.so.preload` 原文。

## 5. 阶段一：只装 dino Custom LUT

```powershell
& $PYTHON -B (Join-Path $LUT_REPO "tools\install.py") `
  --session-dir $SESSION `
  --toolkit-client $CLIENT `
  --python $PYTHON
```

验收：

- 六件套写入 `/setting/zvc/`，读回一致。
- `/etc/ld.so.preload` 出现 `/setting/zvc/libzvc_preload.so`，且保留原有行。
- 冷启动（拔 USB → 关机 → 拔电池 30 秒 → 开机 → 插回）。
- 主菜单出现第 7 个「自定义」标签，滤镜可选、取景生效。

## 6. 阶段二：装 dino Mods（双关闭）

```powershell
& $PYTHON -B (Join-Path $MODS_REPO "tools\install.py") install `
  --session-dir $SESSION `
  --toolkit-client $CLIENT `
  --python $PYTHON `
  --config $CFG_STAGE1
```

验收：冷启动后 dino LUT 与校色版均正常，无异常。

## 7. 阶段三：开启 exposure

```powershell
& $PYTHON -B (Join-Path $MODS_REPO "tools\install.py") install `
  --session-dir $SESSION --toolkit-client $CLIENT --python $PYTHON `
  --config $CFG_STAGE2
```

验收：曝光页出现 Min SS 等新增项，且不影响滤镜与校色。

## 8. 阶段四：开启 5GHz

```powershell
& $PYTHON -B (Join-Path $MODS_REPO "tools\install.py") install `
  --session-dir $SESSION --toolkit-client $CLIENT --python $PYTHON `
  --config $CFG_STAGE3
```

验收：网络菜单出现 2.4G/5G 频段切换；本仓库校色版不触碰 WiFi。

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

## 11. 已知工具链差异

部分 toolkit 版本会在命令输出里插入 `__ZV_BEGIN_<token>__` / `__ZV_DONE_<token>__` 帧标记，导致 dino 安装器的 `sha256sum` 解析失败（报 `Could not verify the CautionConfig file hash`）。

处理方式：在本地写一个包装器清洗输出文本，并把哈希改为「先写临时文件再 `cat` 读取」两段式；**不要放宽任何哈希校验**。
