# AGENTS.md — AI Agent Guide（屏幕校色仅校色版）

本仓库是 [nolan2628/ZVE10-Plugin](https://github.com/nolan2628/ZVE10-Plugin) 的**本地裁剪版**，只保留一代 Sony ZV-E10（`ILCE-ZV-E10`）的机背 LCD 屏幕校色，使用 `ZVP_PROFILE_CAL_ONLY` 构建配置。

- 上游许可证：GNU GPL v3。本版本同为 GPL-3.0，见 [LICENSE](LICENSE)。
- 非官方、非上游维护、不获上游认可。

## Skills Routing

安装、构建、校验、部署、排错或卸载到相机时，先阅读并严格遵循：

- [`.agents/skills/zve10-plugin-install/SKILL.md`](.agents/skills/zve10-plugin-install/SKILL.md)

## 核心红线

1. 仅一代 ZV-E10；其他机型不部署。
2. USB / camtool 严格串行，不并发。
3. 推送前必须 `tools/verify_elf_abi.py` 通过。
4. 只用 `--stage-tmp` 推送，不手工覆写已映射 `.so`，不写 `/tmp/jiritsu/libJit.so`。
5. 不写 `/etc/ld.so.preload`；只用 `dmode=3p` scoped preload。
6. 不手改 `/setting/kemco.txt`，只用 `--enable-coldboot` / `--restore-warmboot`。
7. 写入前先全量备份并核对哈希。
8. 出厂暖启动机器（`warm.ignore_drop=1`）：真冷启动需 `image_drop` + 拔 USB + 关机 + 拔电池 15 秒。
9. 禁止封装一键安装包。

## 构建

```bash
cmake -S . -B build-arm -DCMAKE_TOOLCHAIN_FILE=cmake/zve10_arm_soft.cmake -DZVP_PROFILE_CAL_ONLY=ON
cmake --build build-arm -j
python tools/verify_elf_abi.py build-arm/libzve10plugin.so
```
