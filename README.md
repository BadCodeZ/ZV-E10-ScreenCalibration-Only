# ZV-E10 屏幕校色（仅校色版）

> 基于 [nolan2628/ZVE10-Plugin](https://github.com/nolan2628/ZVE10-Plugin) 的本地修改版。  
> 非官方版本，非上游维护，仅保留屏幕校色功能。  
> 许可证：**GNU GPL v3**（见 [LICENSE](LICENSE)）。

## 这是什么

从 Nolan ZVE10-Plugin 中裁剪出的「只保留机背 LCD 屏幕校色」版本，使用 `ZVP_PROFILE_CAL_ONLY` 构建配置，其余功能（滤镜、WiFi、快门音、纵横比、超采、片门、cRAW、触控、探针、拨杆）均不编译进运行时。

## 上游与许可

- **上游项目**：nolan2628/ZVE10-Plugin
- **上游许可证**：GNU GPL v3
- **本项目性质**：上游的修改版（衍生作品）
- **本项目许可证**：GNU GPL v3（随附 [LICENSE](LICENSE)）
- **版权与归属说明**：见 [NOTICE](NOTICE)
- **逐文件改动清单**：见 [MODIFICATIONS.md](MODIFICATIONS.md)
- **修改说明**：新增 `ZVP_PROFILE_CAL_ONLY` 构建开关、独立源列表、专用 version script；裁剪 UI 与非校色模块；加固偏好原子写与 `cal.cfg` 删除错误传播。
- **非官方声明**：本项目与上游作者无关，不代表上游立场，不获上游认可。

## 分发说明

- 本项目按 GNU GPL v3 分发。
- 任何对外分发（公开仓库、二进制、补丁）必须遵守 GPL v3：保留本 LICENSE、标注修改、提供完整对应源码。
- 若仅作私人仓库保存且未对外分发，GPL 的公开义务暂不触发；一旦公开或分享，即须按 GPL v3 履行。

## 功能范围

保留：

- 机背 LCD 屏幕校色
- 6 档亮度
- 8 项参数
- 预设与自定义
- 原色对比
- 安全复位

不包含：

- 滤镜、调色盘、LIRO / ISP
- WiFi / 5 GHz
- 快门音、纵横比、超采、片门、cRAW
- 原生菜单触控、拍照探针、拨杆重映射

## 安全边界

- scoped preload（`dmode=3p`），不写 `/etc/ld.so.preload`
- SD 门禁、`ZVP_OFF`、`ZVP_UNINSTALL`
- boot guard 两次失败熔断
- ABI / GLIBC 校验
- 不写 `/usr`、不写 Sony Backup、不写 eMMC、不写 WBI

## 构建

```bash
cmake -S . -B build-arm-cal \
  -DCMAKE_TOOLCHAIN_FILE=cmake/zve10_arm_soft.cmake \
  -DZVP_PROFILE_CAL_ONLY=ON
cmake --build build-arm-cal -j
python tools/verify_elf_abi.py build-arm-cal/libzve10plugin.so
```

详细说明见 [CAL_ONLY.md](CAL_ONLY.md)。

## 状态

- 已在一代 ZV-E10 固件 2.02 完成实机验证：安装、校色功能、息屏恢复、`ZVP_OFF` 禁用、`ZVP_UNINSTALL` 卸载、重装恢复。
- 已与 dino Custom LUT 和 dino ZV-E10-Mods（exposure + 5GHz）完成三组件共存实机验证，见 [docs/coexistence-dino.md](docs/coexistence-dino.md)。
- dino 组件分阶段安装步骤见 [docs/dino-install-runbook.md](docs/dino-install-runbook.md)。
