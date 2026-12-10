# Nolan 固定提交子模块获取记录

生成时间：2026-12-10T02:06:53+08:00

获取方式：GitHub codeload `tar.gz/<commit>` 下载，Windows `tar` 校验压缩包完整性后解压到对应目录；未执行 `git clone`，未修改 `.gitmodules`。

提交校验：对每个提交调用 GitHub Commits API，返回的 `sha` 与目标固定提交完全一致。

## 汇总

| 目录 | 上游仓库 | 固定提交 | 提交时间 (UTC) | 文件数 | 压缩包字节数 | 压缩包 SHA-256 | 目录树 SHA-256 |
|---|---|---|---|---:|---:|---|---|
| `camtool/` | `nolan2628/Sony-ZVE-10-Camtool` | `8b5db24a606c5cf62ac6eba613424babdbbb2b6e` | `2026-12-05T14:04:54Z` | 50 | 57855 | `5331c31a32bc1efada92a00bd3e0f9783da04eb0f9fae7db9c4ea318a55c431c` | `dae770f6836ee69f2c78682fcd5ec71a2aea03aa3b8b83f298571c1fd8be4c5a` |
| `lvgl/` | `lvgl/lvgl` | `7f07a129e8d77f4984fff8e623fd5be18ff42e74` | `2024-10-30T07:14:36Z` | 2981 | 71181752 | `8a5e30223fd5b08cdeccb060f45b37a29868d6b1fdfc5bdbdf0dd89aaefb5a0e` | `c9b1db6fa47394cdf0cd98cfc7141323f47869277046d5081aefc24862234f8d` |
| `pmca/` | `ma1co/Sony-PMCA-RE` | `a82f5baaa8e9c3d9f28f94699e860fb2e48cc8e0` | `2022-08-18T12:46:04Z` | 208 | 142166 | `875b5f316eba648b51a1d61ecd5c0de1ce5358207d5b555f4790429500455cd3` | `45c16a5cead23e0b2ad08e8c9dae39ac67812a7dc607d7e0fbaf1b7cf21e9214` |

目录树 SHA-256 的计算口径：递归枚举目录下所有普通文件，按完整路径的 ordinal 顺序排序；每行生成 `相对路径<TAB>文件SHA-256`，使用 `/` 作为路径分隔符；所有行以 LF 连接且末尾不额外添加换行；对该 UTF-8 字节串计算 SHA-256。

## 来源 URL

### camtool

- 压缩包：<https://codeload.github.com/nolan2628/Sony-ZVE-10-Camtool/tar.gz/8b5db24a606c5cf62ac6eba613424babdbbb2b6e>
- 提交元数据：<https://api.github.com/repos/nolan2628/Sony-ZVE-10-Camtool/commits/8b5db24a606c5cf62ac6eba613424babdbbb2b6e>

### lvgl

- 压缩包：<https://codeload.github.com/lvgl/lvgl/tar.gz/7f07a129e8d77f4984fff8e623fd5be18ff42e74>
- 提交元数据：<https://api.github.com/repos/lvgl/lvgl/commits/7f07a129e8d77f4984fff8e623fd5be18ff42e74>

### pmca

- 压缩包：<https://codeload.github.com/ma1co/Sony-PMCA-RE/tar.gz/a82f5baaa8e9c3d9f28f94699e860fb2e48cc8e0>
- 提交元数据：<https://api.github.com/repos/ma1co/Sony-PMCA-RE/commits/a82f5baaa8e9c3d9f28f94699e860fb2e48cc8e0>

## 关键文件校验

以下关键文件均已确认存在，并记录 SHA-256：

### camtool

| 文件 | SHA-256 |
|---|---|
| `cam.py` | `337637f13587ed818dd9e01e46384d0a589079e80ac38536158a3130fefc95e9` |
| `README.md` | `58f54841728df0d737c9b85d61609df45aaa373419cf281d7073c71ccd53dade` |
| `requirements.txt` | `c733c7a77a732609ad0734d9e2859efd70aee7fb98e0e644bc6cacd745de87c8` |
| `build_exec_payload.py` | `df364d1a332030aa51fb1addf7c7097980611c2101a98c112cd8ef54d3ff5f77` |
| `payload/libJit_exec.so` | `c22deba2d43a6643c628a0dd5e7f524fa7b50dcc766fcee0eb37d667895c4b24` |

### lvgl

| 文件 | SHA-256 |
|---|---|
| `lvgl.h` | `e183b111a74bd653a03f9c1e7541cc4da5243a2ab863e4ac3aa8f4ef098b2a4c` |
| `lv_version.h` | `aee0c9bb962e6c23d609e144c2fbc6a9ec0e4ce01da6d788edbb618e42dbf082` |
| `CMakeLists.txt` | `fec2e2954725d69c1045c3946e62827d610e28e908e4435d01d0f84d2b864e47` |
| `src/core/lv_obj.c` | `56acf6b69b5391eb84ed8a4582a2243b59b720ef3bdde7f0edad3414072d938e` |
| `src/display/lv_display.c` | `c59142dac474e0ffa8cea5a98ed8731e9819a1b57afc4cb8756c3aa8849d4dd2` |

### pmca

| 文件 | SHA-256 |
|---|---|
| `pmca-console.py` | `dc09ac08d80bca2af1dec78bab5cd983fde3cf0df51d989c03bc3ee8f1c5f67c` |
| `pmca-gui.py` | `f83e4bed4ed9f8ba3b32ee2ccbf6cf6d2ca8479ba984eaa956607fb8a2ec8f58` |
| `README.md` | `779f36d8cf20c878ff8245d2d69fab1fcf0f77c2c5a58f00dddbb99c44379fa3` |
| `pmca/__init__.py` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `pmca/platform/backend/senser.py` | `ec48232de062781fa05d7f0edd81626ab9c07fe2d3a1c3379e30fc24a776f0e1` |
| `updatershell/pack.py` | `15a37fe5d46147fa82ed7217ab47caf9804fe7779de64d8923b65f93ced00013` |
