# MODIFICATIONS

本文件按 GNU GPL v3.0 第 5(a) 条要求，说明本修改版相对上游的改动。

- 上游：`nolan2628/ZVE10-Plugin`
- 基线提交：`07512df60e9c1f2a5ef437fa505661b7800c5eef`
- 改动日期：2026-12-10、2026-12-11（Asia/Shanghai）
- 改动性质：新增 `ZVP_PROFILE_CAL_ONLY` 裁剪构建配置，只保留机背 LCD 屏幕校色

## 一、源码修改

| 文件 | 改动 |
| --- | --- |
| `CMakeLists.txt` | 新增 `ZVP_PROFILE_CAL_ONLY` 选项、`ZVP_CAL_ONLY_LOGIC_SOURCES` 独立源列表、cal-only 专用 version script；`ZVP_PROFILE_CAL_ONLY` 与 `ZVP_ENABLE_CAPTURE_PROBE` 互斥校验；cal-only 下清空 ASM 与额外源、关闭各功能宏 |
| `src/zvp_entry.c` | 新增 `prefs_atomic_write()`（临时文件 + fsync + rename）；cal-only 下偏好保存只更新 C1 与翻转字段；cal-only 链接桩；共用视觉唤醒链；`load_prefs_and_apply` 在 cal-only 下被调用；门禁 block 只删 `cal.cfg`；UI/动作面板/声音/纵横比/推流相关路径加宏门控；UI 空指针加固 |
| `src/zvp_recovery.c` | `restore_bytes` / `restore_backup_vals` / `restore_zoom_backup_vals` 加条件编译；cal-only 下 trigger 允许空 wifi 回调，只回调 `full_reset` |
| `src/zvp_native_bridge.c` | cal-only 下不解析 `Backup_read` / `Backup_write`；LUT / YAP / DCV 区块条件编译 |
| `src/zvp_ui.c` | cal-only 下 `zvp_ui_build` / `switch_page` / `refresh` / `sync_overlay` / `handle_nav_key` 只保留校色页与最小设置页（C1、翻转、安全复位、门禁）；关键对象空指针检查 |
| `src/zvp_input_hook.c` | cal-only 下 FN 长按透传原厂行为 |
| `src/zvp_color_cal.c` | `cal.cfg` 删除失败向上传播（上游为 `(void)` 忽略返回值） |

## 二、新增文件

| 文件 | 用途 |
| --- | --- |
| `cmake/zve10plugin_calonly.ver` | cal-only 专用符号导出 allowlist + `local: *;` |
| `tools/audit_calonly_profile.py` | 从 CMake 派生编译源清单、Backup mangled 规则、capture probe 一致性、version script 审计 |
| `CAL_ONLY.md` | cal-only 保留/移除说明、构建命令、验证结果 |
| `README.calonly.md` / `README.calonly.en.md` | 裁剪版说明与 GPL 声明 |
| `THIRD_PARTY_LICENSES.calonly.md` | 上游来源与合规要求 |
| `NOTICE` | 上游作品、版权归属与商标说明 |
| `MODIFICATIONS` | 本文件，逐文件改动说明 |
| `AGENTS.md` | 裁剪版的 Agent 指引与红线 |
| `docs/coexistence-dino.md` | 与 dino 组件三组件共存的实机验证记录 |
| `docs/dino-install-runbook.md` | dino 组件分阶段安装流程 |
| `third_party/FETCH_MANIFEST.md` | 子模块来源与哈希记录 |

## 三、文档修改

| 文件 | 改动 |
| --- | --- |
| `README.md` | 替换为裁剪版说明（原上游完整版说明移除） |
| `README.en.md`、`README.vi.md` | 删除（内容为上游完整版介绍，与裁剪版不符） |
| `.agents/skills/zve10-plugin-install/SKILL.md` | 按裁剪版重写：单构建配置、`build-arm` 产物、写入前全量备份、真冷启动步骤（拔 USB + 拔电池） |
| `.gitignore` | 增加排除相机备份数据与本地审计输出 |

## 四、预编译产物

| 文件 | 改动 |
| --- | --- |
| `prebuilt/libzve10plugin.so` | 替换为 cal-only 构建产物（921,036 B，SHA-256 `64badff762c4b63996d1cd633ec8cef6fc844abfb6a630e7b19c7d7d6e19658e`） |
| `prebuilt/libzve10plugin-en.so` | 删除（上游完整版英文产物，不适用于裁剪版） |

## 五、未改动的部分

- 门禁（`zvp_gate.c`）、启动看门狗（`zvp_recovery.c` 的 boot guard 段落）、ABI/GLIBC 约束、`dmode=3p` scoped preload 机制、`im.elf` 进程校验，均沿用上游设计，未放宽。
- 校色的 VPH 物理地址、槽位写入顺序、CRC、dirty 触发、settle 补刷、shutdown reset 逻辑沿用上游。
