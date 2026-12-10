# 与 dino 插件共存（三组件实机验证）

> 适用：Sony ZV-E10 一代 `ILCE-ZV-E10`，固件 `30110_05.2025031501`（2.02）
> 组合：本仓库（屏幕校色仅校色版）+ dino Custom LUT + dino ZV-E10-Mods（exposure + 5GHz）
> 状态：**四个阶段全部实机验证通过**

## 1. 结论

三个组件可以同时运行，互不破坏。相机未变砖，未写 `/usr`、未写 Sony Backup、未写 eMMC/WBI。

## 2. 三者如何分工

| 组件 | 作用对象 | 写入位置 | 加载方式 |
| --- | --- | --- | --- |
| 本仓库（校色版） | 机背 LCD 面板输出（VPH） | `/setting/zvc/cal.cfg` | `/setting/mode/dmode=3p` scoped preload |
| dino Custom LUT | ISP 成像（预览 + JPEG） | `/setting/zvc/*`（滤镜六件套） | `/etc/ld.so.preload` |
| dino Mods | 原生菜单（曝光页 / WiFi 频段） | `/setting/zvm/*` | `/etc/ld.so.preload` |

关键点：

- 校色版与 LUT 写的是不同内存段（`0x044…` vs `0x63…`），互不覆盖。
- 校色版只用 `dmode=3p`，不碰 `/etc/ld.so.preload`；dino 组件用该文件，两行并存。
- `/setting/zvc/` 共用目录但文件名不重叠，`cal.cfg` 不会被 dino 覆盖。

## 3. 实测写入结果

`/etc/ld.so.preload` 最终内容：

```text
/setting/zvc/libzvc_preload.so
/setting/zvm/libzvm_preload.so
```

`/setting/mode/`：`dmode=3p`、`preload=/usr/tool/libmcheckb.so:/log/libzve10plugin.so`

`/setting/zvm/zvm.cfg`：`exposure=1`、`wifi_5g=1`、`wifi_b=2`、`wifi_c=22`

`/setting/zvc/cal.cfg`：88 B，MD5 `21bee2845bedde7ebf62d6f83e884bda`（安装前后完全一致）

`/usr/lib/CautionConfig.so`：原厂，字节 `20`（未被改动）

Backup 属性：`0x01071c54=00`、`0x00a5000b=09`、`0x00a5000c=09`（未被改动）

## 4. 验证证据

| 项目 | 证据 |
| --- | --- |
| dino LUT 生效 | 主菜单出现第 7 个「自定义」标签，滤镜可选 |
| exposure 生效 | `/tmp/zvm_mod.log`：`exposure: page 6/12 assembled rows=6`、`page 7/12 assembled rows=3`、`tab1 expanded to 12 pages init` |
| 5GHz 生效 | `/tmp/zvm_mod.log`：`wifi: native reader and RAM menu byte ready`、`wifi: menu attribute read` |
| 校色版未受影响 | `cal.cfg` MD5 不变；按 C1 校色菜单正常 |
| 三方共存启动 | 冷启动后三者同时加载，无异常 |

5GHz 走纯内存实现（伪造 `Backup_read` + 改 RAM 菜单字节），不写 Backup 属性。

## 5. 安装顺序（已验证）

```text
1. 先装本仓库校色版并单独验证（见主 README / 安装 Skill）
2. 再装 dino Custom LUT，冷启动验证第 7 标签
3. 再装 dino Mods，配置 exposure=0、wifi_5g=0，冷启动验证共存
4. 打开 exposure=1，冷启动验证曝光页扩展
5. 最后打开 wifi_5g=1，冷启动并访问 WiFi 菜单确认频段选项
```

每一步都要冷启动验证，异常立即停止。

## 6. 冷启动要求

零售机 `warm.ignore_drop=1`，USB 线会给机身供电，必须：

1. 拔掉 USB 数据线
2. 电源键关机，等屏幕全黑、指示灯灭
3. 取出电池，等 30 秒
4. 装回电池开机
5. 再插回 USB

否则会继续从 WBI 快照恢复，配置不生效。

## 7. 卸载与回滚

| 目标 | 操作 |
| --- | --- |
| 禁用本仓库校色版 | SD 卡根目录放空文件 `ZVP_OFF`，冷启动一次 |
| 卸载本仓库校色版 | SD 卡根目录放空文件 `ZVP_UNINSTALL`，冷启动一次 |
| 禁用 dino 滤镜 | 删除 `/etc/ld.so.preload` 中 `/setting/zvc/libzvc_preload.so` 行，或放 `/setting/zvc/zvc.disable` |
| 禁用 dino Mods | `zvm.cfg` 改 `exposure=0`、`wifi_5g=0` |
| 卸载 dino Mods | dino Mods 的 `tools/install.py uninstall` |

**红线：三方共用 `/etc/ld.so.preload`，任何一方卸载只能删自己那一行，不得清空整个文件。**

## 8. 已知限制

1. 只在 2.02 上实测；2.03 未在本组合下复核。
2. dino 官方对 Windows + 2.02 的 toolkit 组合未做验证声明，本次为自测通过。
3. dino 的 `exposure:` / `wifi:` 日志写在 `/tmp/zvm_mod.log`，冷启动后重建，不持久。
4. 本仓库不含 dino 代码；共存时需要分别从 dino 的两个仓库获取组件。
