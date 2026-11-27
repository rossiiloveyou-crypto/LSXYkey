# 蓝色星原汉化 · 自维护手册（v1）

> 建立时间：2026-11-27　适用对象：日服（台服同理，把 jp 换成 tw）
> 目标：作者停更后，你自己还能跟着游戏版本把汉化续下去。

---

## 一、已核实的事实（不是推测）

| 项目 | 状态 | 证据 |
|---|---|---|
| payload 完整性 | ✅ 29/29 与 deployment 的 size+SHA256 完全一致，无多余文件 | `自维护/payload-verify.json`、`自维护/ASSET-LEDGER.md` |
| 源码工具链 | ✅ 已从 GitHub main 恢复，与包内 `tools/` 清单 **同版本**（6 个关键文件哈希一致） | `_src/Azur-Promilia-Chinese-Translation-Script-main` |
| 加密范围 | ⚠️ 只有 **4 个**文件是 mmap 加密，其余全是明文 | `自维护/payload-headers.json` |
| 日服加密文件 | 文本池 133.6 MB + 语言表 28.8 MB 共 2 个 | 同上 |

**日服汉化实际只动这些**：文本池、语言表、7 个 default 包（字体/UI）、1 个 static 包、`resources.assets`（启动文案）、启动器 `app.asar`。

---

## 二、必须守住的三样资产

| 资产 | 现在在哪 | 怎么守 |
|---|---|---|
| 1. 译文成品（payload） | `蓝色星原简体汉化/payload/` | 已核验。**再复制一份到别的盘冷备**，这是译文唯一载体 |
| 2. 原版资源 | 游戏目录内 `.zhcn-jp-crc-readonly-3219598-backup/`（装完汉化才有） | 装好后**立刻**整目录复制到 `自维护/orig-3219598/`，没有它就做不了"新旧对齐" |
| 3. 译文库（key→中文） | 尚未导出 | 需要先解决 keystream（见第五节） |

---

## 三、缺口清单（按阻塞顺序）

1. **keystream（4096 字节周期流）** —— 唯一硬缺口。没有它，那 4 个加密文件解不开也封不回去。
2. **Python 3.11 + `UnityPy` `fonttools` `lz4` + Node.js** —— 制作链依赖。目前本机没有 `python`。
3. **国服包体** —— 只有新剧情/新活动文本需要它来取官方简中串和官方 hash。
4. **日服客户端路径** —— 用于每次更新后的体检。

---

## 四、每次游戏更新后的例行体检（3 分钟，先判断要不要动手）

```powershell
# 1) 看新版本清单摘要（把 <ver> 换成实际版本号）
python _src\Azur-Promilia-Chinese-Translation-Script-main\CRC工具\crc\crcchain.py inspect ^
  "E:\YostarGames\AZUPRO_JP\AzurPromiliaJP_Data\.res\raw_base_package\ManifestFiles\0release_raw_base_package_<ver>.bytes"

# 2) 校验游戏当前的包与清单是否匹配（original=原版 / localized=你的汉化）
python ...\crcchain.py verify <manifest.bytes> "<游戏>\AzurPromiliaJP_Data\.res\raw_base_package\BundleFiles\<bundle>.r"
```

| 判定 | 现象 | 处理 |
|---|---|---|
| **A 兼容** | 汉化涉及的 `.r` 在清单里的 size/crc 仍未变 | **什么都不用做**，继续玩 |
| **B 需重打包** | 新 `.r` 的 size 或 crc 变了 | 走第五节 |
| **C 结构变** | 清单解析失败 / bundle 数异常 / 加密 flags 变 | 先跑 `jp_crc/jp_layout_probe.py` 重新摸布局，可能要改代码 |

---

## 五、重打包标准流程（B 情况）

### 0) 改掉三处硬编码（每次更新几乎都要改）
`CRC工具/jp_crc/raw.py`、`bundles.py`、`baseline.py` 里有作者机器路径与写死的 bundle 名：

| 位置 | 内容 | 改成 |
|---|---|---|
| 环境变量 `AZUR_JP_ROOT` | `E:\YostarGames\AZUPRO_JP` | 你的日服安装根目录 |
| 环境变量 `AZUR_WORK_DIR` | 作者的工作目录 | 你的工作目录（放旧 payload 副本） |
| `raw.py` 的 `POOL` / `TABLE` | `.res/raw_base_package/BundleFiles/z5xzl….r` 等 | **从新清单里重新定位**（bundle 名是 base38 随机串，版本一更新就换） |
| `baseline.py` 的 `BACK` | `.zhcn-jp-3219598-backup` | 新版本号对应的备份目录 |

### 1) 备份现场
```powershell
# 先还原（双击 双击运行.bat → 2），再把原版 4 个文件复制到 自维护\orig-<新版本>\ 下
```

### 2) 解密新版原版 + 定位文本文件
```powershell
python ...\resource_decode\decode_mmap.py     # 需要 local_mmap_key.bin / local_mmap_iv.bin，或改造成直接吃 keystream
```
定位方法：解密后扫 `LRGB1001` 签名找语言表；pool 头 `base == 4120` 找字符串池；UnityPy 找 `Font` 对象。

### 3) 搬译文（核心）
```powershell
python ...\jp_crc\raw.py        # 新原版 + 旧 payload → 固定尺寸候选（保持 pool 总长不变）
python ...\jp_crc\bundles.py    # UnityFS 重新打包 + LZ4 块再加密
python ...\jp_crc\build_release.py   # 生成新的 jp-deployment.json 与 payload 目录
python ...\jp_crc\finalize.py   # 安装收据 + 桌面副本
```

**硬约束：等长。** 中文比日文长就塞不进去，只能缩写或保留日文。这是方案天花板。

### 4) 验证
- `python ...\crc\crcchain.py verify <新manifest> <新.r>` 必须全绿
- 菜单 `6` 完整校验
- 进游戏看字幕 → 记下"服务端是否放行"

---

## 六、keystream 的三条获取路径

`.r` 的加密本质（`decode_mmap.py`）：
```
文件 = 4120 字节头 + 正文 XOR（4096 字节周期流，从偏移 4120 起）
流 = AES-256-CBC(key, iv) 解开 header[8:] → 4096 字节 → 按 256 块旋转拼接
```

| 路径 | 难度 | 说明 |
|---|---|---|
| A. 内存 dump | ★★ | 让游戏加载一次资源，在解密后的内存页把 4096 字节流 dump 出来，永久复用 |
| B. 找常量 | ★★★ | 32B key + 16B iv 通常硬编码在 native 侧（`GameAssembly.dll` 或插件 dll），找到后写成 `local_mmap_key.bin` / `local_mmap_iv.bin` |
| C. 借道 | ★★★★ | 用已知明文对反推流片段，一般不用 |

**A 是最优解**：流是常量，dump 一次就行；而且不需要 AES key。

---

## 七、红线

1. **旧 payload 不能直接塞进新版客户端**——它是"旧原版+译文"的整体替换，脚本会因 SHA 不符直接拒绝。
2. **绝不改 manifest**（`0release_*.bytes/.hash`）。作者整套方案就是靠"清单只读 + 等长 + CRC 配平"绕过校验，改清单会被启动器 MD5 修复打回。
3. **失败就还原**，别删 `.zhcn-jp-*-backup`。备份删了只能重下游戏。
4. **服务端校验没人验证过**（`finalize.py` 里写着 `runtime_login_verified: false`）。每次大版本先在可丢弃账号上试。
5. **最稳兜底**：把"能玩 + 中文正常"的整个旧客户端目录冷备一份，出问题就退回旧版本。

---

## 八、里程碑

- [x] payload 核验（29/29）
- [x] 源码工具链恢复
- [ ] 装 Python + UnityPy/fonttools/lz4
- [ ] 拿到 keystream → 导出译文库（key/id → 中文）
- [ ] 用旧 payload 复现一次重打包（对当前版本，dry-run 不装）→ 证明流水线可跑
- [ ] 下次游戏热更时实战一次

### 5. 2026-11-27 13:5x 重大进展：bundle key 已拿到

突破口在源码 `resource_decode/nofog.py` 的注释：**签名是蛮啾定制的，不是 UnityPy 默认的 UnityCN**。

    asm.UNITY3D_SIGNATURE = b'#$manjuuunity*!@'

用正确签名（而不是 `#$unity3dchina!@`）在**解密后的 global-metadata.dat** 里重搜，立刻命中：

| 项 | 值 |
|---|---|
| UnityFS key（hex） | `7a346c32336268352333356826333231` |
| UnityFS key（ASCII） | `z4l23bh5#35h&321` |
| 定位 | metadata 偏移 3,025,888 |
| 签名 | `#$manjuuunity*!@` |
| 保存位置 | `自维护/bundle-key.txt` |

验证：用 key + 签名成功解开 payload 里的 `rpgxilrqhjgj9am5g799fa.r`（11.7 MB），对象为 Font ×1 / Material ×1 / Texture2D ×1 / AssetBundle ×1 —— 字体包，说明解密链通了。

用法：

    import UnityPy
    from UnityPy.helpers import ArchiveStorageManager as asm
    asm.UNITY3D_SIGNATURE = b'#$manjuuunity*!@'
    UnityPy.config.FALLBACK_UNITY_VERSION = '2022.3.62f1'
    UnityPy.set_assetbundle_decrypt_key(bytes.fromhex('7a346c32336268352333356826333231'))
    env = UnityPy.load(r'某个.r')

踩坑记录：之前用默认签名 `#$unity3dchina!@` 暴力搜索了 metadata（350 万候选）、Base.dll、exe、UnityPlayer.dll、GameAssembly.dll（3.1 亿窗口）、26 种派生假设、UTF-16/hex/base64 候选，全部 0 命中 —— 原因就是签名错了，不是 key 不在。

### 6. 还差最后一层：mmap 加密（文本池 + 语言表）

日服的 `raw_base_package/BundleFiles/z5xzl….r`（133 MB 文本池）和 `raw_streaming_package/BundleFiles/fcl0wx….r`（28 MB 语言表）走的是另一套：`header=(1,4112)` + AES 派生的 4096 字节 XOR 周期流。
需要 `local_mmap_key.bin`（32 字节）+ `local_mmap_iv.bin`（16 字节），作者也没提交。
### 6. 还差最后一层：mmap 加密（文本池 + 语言表）

日服的 `raw_base_package/BundleFiles/z5xzl….r`（133 MB 文本池）和 `raw_streaming_package/BundleFiles/fcl0wx….r`（28 MB 语言表）走的是另一套：`header=(1,4112)` + AES 派生的 4096 字节 XOR 周期流。
需要 `local_mmap_key.bin`（32 字节）+ `local_mmap_iv.bin`（16 字节），作者也没提交。

**重要实测（2026-11-27 14:00）**：把 payload 里 7 个 default_package bundle 全部解开，对象类型只有 Font / Material / Texture2D / MonoBehaviour，**没有任何 TextAsset**，中文计数 0。
结论：**剧情与 UI 文本 100% 在 mmap 层的文本池 + 语言表里**，字体包只负责“中文能不能显示出来”。所以 mmap 层不是可选项。

已排除的 mmap key 来源：
- metadata 里 1,179 个 64-hex × 2,432 个 32-hex 的全部组合（2,867,328 次）→ 未中
- metadata 里全部 55,574,805 个「key32 紧邻 iv16」窗口 → 未中
- bundle key 的 4 种派生（sha256/md5/XOR）→ 未中

**两条剩余路线**：
1. 在 `AzurPromiliaJPBase.dll` / `UnityPlayer.dll` / `GameAssembly.dll` 里做同样的相邻暴力（后台进行中）
2. **运行时 dump（推荐，不需要 key）**：XOR 是对称的，只要拿到某个文件“解密后的明文”，就能反推出它自己的 4096 字节流（流 = 密文 XOR 明文），从此该文件可随意读写。做法：游戏加载文本表时，扫描进程内存找 `UnityFS` 开头的大块并 dump。每版只需对新文件做一次。

---

## 九、实测更正（2026-11-27，第一次现场体检）

### 1. 加密其实是两层，不止一层

| 层 | 名称 | 涉及文件 | 需要的钥匙 |
|---|---|---|---|
| L1 | YooAsset mmap 加密（header=(1,4112) + 4096 字节 XOR 流） | 日服 2 个（文本池 133.6 MB、语言表 28.8 MB）；台服 2 个 | keystream（AES(key,iv) 派生） |
| L2 | UnityFS ArchiveStorage 加密（bundle 内部块） | **其余全部 .r**（字体/UI/静态包） | Unity 的 CN key |

实测报错：

    LookupError: The BundleFile is encrypted, but no key was provided!
    key_sig  = b'q.M*Q6M+G#`}`^<4'
    data_sig = b'j\xea\x96\xacB\x9d\x18Q\x8f\xb2=O\xf7\xac>O'

**L2 的钥匙有现成解法**：UnityPy 自带暴力搜索，直接从 IL2CPP 的 global-metadata.dat（或内存 dump）里找 key：

    import UnityPy
    key = UnityPy.helpers.ArchiveStorageManager.brute_force_key(
        r"D:\data\YostarGames\AZUPRO_JP\AzurPromiliaJP_Data\il2cpp_data\Metadata\global-metadata.dat",
        b"q.M*Q6M+G#`}`^<4",
        b"j\xea\x96\xacB\x9d\x18Q\x8f\xb2=O\xf7\xac>O")
    UnityPy.set_assetbundle_decrypt_key(key)

### 2. 环境已就绪
py -m pip install UnityPy fonttools lz4 已完成：UnityPy 1.25.4 / fontTools 4.69.1 / lz4 正常（Python 3.14）。
解析时要设 UnityPy.config.FALLBACK_UNITY_VERSION = "2022.3.62f3"（bundle 头里是 5.x.x）。

### 3. 现场状态（2026-11-27 10:20）
- 日服客户端**正在下载**：D:\data\YostarGames\AZUPRO_JP\AzurPromiliaJP_Data 下 2729 个 .tmp，.res 尚未生成 → **此时不能装任何汉化**。
- 日服启动器 app.asar 当前 **71,799,908 字节**，而汉化包基线是 **71,397,348 字节** → **启动器已更新，汉化包不认**。这是"版本漂移"的第一个实证。

### 4. 正确顺序（重要）
1. 等启动器把游戏本体下完（.res 出现、.tmp 归零、AzurPromiliaJP.exe.tmp 变成正式 exe）
2. 首次启动进游戏一次（让客户端把资源落到最终状态）
3. **立刻备份原版**：把 AzurPromiliaJP_Data\.res 里汉化涉及的 10 个文件复制到 自维护/orig-<版本>
4. 取 L2 key（brute_force_key）+ 取 L1 keystream
5. 再按第四节体检、第五节重打包

