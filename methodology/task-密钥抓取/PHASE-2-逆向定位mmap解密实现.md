# ⚡ FAST · P2 施工蓝图：逆向定位 mmap 外层的解密实现

> **执行者**：agent。本文件自包含。
> **风险等级**：高（纯静态分析，不改游戏文件、不注入进程）
> **执行位置**：主仓（串行）。前置：P1 已判定 ⛔（内存无常驻明文）。
> **文档规范**：`../methodology/BLUEPRINT-撰写规范.md` §6.4.3

---

## 一、施工要点

### 0. 已经有的事实（不要重新挖）

撰写者在派单前已做完只读侦察，结论如下 —— **这些是实测，不是推测**：

| # | 事实 | 出处 |
|---|---|---|
| 1 | 外层的实现类型在 metadata 里叫 **`Azur.Core.MMap`**（出现 327 次），配套类型有 `MMapManager`、`MMapEncrypter`、`MMapXorWR`、`MMapBlockWR`、`MMapRawWR`、`IMMapWR`、`IMMapViewStream`、`MMapReadHelper`、`MMapBuffer`、`NewTableMMap`、`DataStreamReaderXCMMap`、`Azur.Core.MMap.VString`、`VStringHashWR` | `自维护/metadata.decrypted.dat` 字符串扫描 |
| 2 | **`MMapXorWR` 这个名字直接坐实了「XOR 写/读」** —— 与 P1 反推的「4096 周期 XOR 流」互相印证 | 同上 |
| 3 | YooAsset 解密接口全套都在：`IDecryptionServices` / `IWebDecryptionServices` / `IEncryptionServices` / `FileOffsetDecryption` / `FileStreamDecryption` / `DecryptResult` / `DecryptFileInfo` | 同上；`GameAssembly.dll` 亦有同名 il2cpp 字符串 |
| 4 | Unity 侧有两个关键 API：`UnityEngine.AssetBundle::SetAssetBundleDecryptKey(System.String)`、`UnityEngine.AssetBundle::SetOverrideDecryptFunction(System.IntPtr)` | `GameAssembly.dll` 偏移 229240823 |
| 5 | 配置字段名 `overrideDecryptionKeyBase64`、`EncryptionMethod`、`KeyEncryptionMethod`、`EncryptionPolicy` 存在 | metadata |
| 6 | **`AzurPromiliaJPBase.dll` 里的 `Decrypt` 全是内嵌 OpenSSL 的符号**（`rsa_ossl_*` / `evp_EncryptDecryptUpdate`），**不是**游戏逻辑 —— 不要再去这个 DLL 里找了 | 偏移 5986539 / 5776153 上下文 |
| 7 | `Azur.Core` / `MMap` 成对出现在 `GameAssembly.dll` 偏移 **265140000** 附近（类型名字符串表区） | grep `-abo` |
| 8 | 游戏目录里**没有** `EncryptKey.bytes`，也没有任何含 key 的小配置文件（已全盘搜过） | `find` + `grep` |

> 🔴 **结论**：外层解密是 **C# 层（YooAsset + `Azur.Core.MMap`）**，不是 native。目标文件是 `GameAssembly.dll`（311 MB），元数据用已解密的 `自维护/metadata.decrypted.dat`。

### 1. 装工具（用户已授权下载）

```powershell
# 1.1 .NET 运行时（Il2CppDumper 是 C# 程序）
winget install --id Microsoft.DotNet.DesktopRuntime.8 -e --accept-source-agreements --accept-package-agreements
dotnet --version        # 期望：8.x 或更高

# 1.2 Il2CppDumper（取最新 release 的 zip）
#     https://github.com/Perfare/Il2CppDumper/releases
#     解压到 D:\蓝色星源\自维护\tools\Il2CppDumper\
```

### 2. dump 出方法表

```powershell
cd D:\蓝色星源\自维护\tools\Il2CppDumper
.\Il2CppDumper.exe "D:\data\YostarGames\AZUPRO_JP\GameAssembly.dll" "D:\蓝色星源\自维护\metadata.decrypted.dat" "D:\蓝色星源\自维护\il2cpp-out"
```

**注意**：metadata 必须用**已解密**的那份（`自维护/metadata.decrypted.dat`，头是 `AF 1B B1 FA`）；用游戏目录里那份加密的会直接失败。

### 3. 在 dump 里定位目标方法

```powershell
# 期望：能看到 Azur.Core.MMap 命名空间下的类型与方法（含 RVA 注释）
Select-String -Path D:\蓝色星源\自维护\il2cpp-out\dump.cs -Pattern 'MMapEncrypter|MMapXorWR|MMapManager|Azur.Core.MMap' | Select-Object -First 40
```

要抓的具体方法（按优先级）：

1. `MMapEncrypter` 的所有方法（名字里含 `Encrypt` / `Decrypt` / `Key` / `Init`）
2. `MMapXorWR` 的方法（它就是读写流的那层）
3. `MMapManager` 的初始化（key 从哪来）

### 4. 反汇编这些方法，找 key 的来源

用 capstone（`pip install capstone`）按 RVA 反汇编，重点看：

- 是否出现 **32 字节 / 16 字节常量**（`mov` 立即数、`.rdata` 引用）
- 是否调用 AES 相关（C# 的 `System.Security.Cryptography.Aes` 会落在 `GameAssembly.dll` 的 icall 上）
- key 是否来自 **`EncryptionMethod` / `overrideDecryptionKeyBase64` 字段**（若是，追该字段的赋值点，可能来自配置或服务器）
- 是否用 **bundle header 的 4112 字节**参与派生（`0x1010` = 4112 立即数）

### 5. 验证（唯一有意义的一步）

> 2026-11-27 执行修正：下方 UnityFS 示例及原 A-04 保留为历史，实测正文为自定义 mmap。正确做法为 AES 解密 disk[8:4120] 后 PKCS7 去填充；正文绝对位置 p 使用 K[(p+K[(p>>12)&255])&4095]。语言表目录解析通过，文本池全量语义解析尚未闭合；详见完成报告。

拿到候选 key/iv 后，直接对磁盘文件验证：

```python
# 期望：正文首 7 字节 == b'UnityFS'
from Crypto.Cipher import AES
h = open(DISK,'rb').read(4120)
dec = AES.new(key, AES.MODE_CBC, iv).decrypt(h[8:8+4096])
stream = b''.join(dec[dec[b]:] + dec[:dec[b]] for b in range(256))
body = open(DISK,'rb').read(4136)[4120:]
print(bytes(x ^ y for x, y in zip(body, stream[:16]))[:7])   # 期望 b'UnityFS'
```

## 二、要实现的功能

| 编号 | 功能 | 自动验证 | 人工验证 | 档 |
|---|---|---|---|---|
| F-01 | 用 Il2CppDumper 产出可读的方法表 | A-01 | — | O |
| F-02 | 定位 `MMapEncrypter` / `MMapXorWR` 的方法地址 | A-02 | — | O |
| F-03 | 从反汇编中确定 key/iv 的来源（常量 / 字段 / 派生） | A-03 | — | O |
| F-04 | 用得到的 key 解出 UnityFS 正文 | A-04 | — | O |
| F-05 | 闭环：重新加密与磁盘逐字节一致 | A-05 | — | O |

> 本 Phase **无 M 档人工验证点**（纯静态分析，机器判定即可）。

## 三、成功判据

| # | 命令 | 期望值 | 失败处置 |
|---|---|---|---|
| A-01 | `dotnet --version` + Il2CppDumper 运行 | 版本 ≥ 8；`il2cpp-out\dump.cs` 存在且 > 10 MB | 装运行时失败 → 报告环境受阻，停止 |
| A-02 | `Select-String dump.cs -Pattern 'MMapEncrypter'` | ≥ 1 个类型，含方法列表 | 若 dump.cs 里没有该类名 → metadata 与 DLL 不匹配，核对版本 |
| A-03 | 反汇编输出 | 明确写出「key 来自 X」的结论（常量值 / 字段名 / 派生公式） | 若判定为「运行期生成」，直接进停止条件 ② |
| A-04 | 验证脚本 | `b'UnityFS'` | key 不对 → 回 A-03 换假设 |
| A-05 | `python 自维护/verify_closure.py <disk> <plain> <stream>` | `True` | 同 A-04 |

> **充分判据**：A-04 + A-05 同时成立（能解 + 能原样加回去）。
> **启发式**：A-02/A-03 只是过程指标，不能当结论。

## 四、人工验证点

**本 Phase 无 M 档人工验证点**，也不需要开游戏。
（唯一可能的人为动作：若 `winget install` 被策略拦住，需要人手动装 .NET 运行时 —— 这属于环境前置，记 `H-C` 欠账即可，不阻塞分析推进。）

## 五、停止条件

1. **`dotnet` 装不上或 Il2CppDumper 跑不起来** → 停下报告，不要绕去装整套 SDK。
2. **A-03 判定 key 为运行期生成 / 服务器下发**（例如来自登录响应或设备指纹） → **立即停止**，把结论写回报告；这意味着静态路线终结，转「放弃文本层自维护」。
3. **dump.cs 里找不到 `Azur.Core.MMap`** → metadata 与 GameAssembly 不是同一版本，停。
4. 任何一步需要**修改游戏文件或注入进程** → 停，那已超出 P2 范围。

## 六、回退

本 Phase **只读游戏文件、只写 `自维护/`**；删除 `自维护/tools/`、`自维护/il2cpp-out/` 即可完全回退。游戏与汉化不受影响。