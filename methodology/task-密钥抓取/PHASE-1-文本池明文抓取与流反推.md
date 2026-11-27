# ⚡ FAST · P1 施工蓝图：文本池明文抓取与 XOR 流反推

> **执行者**：agent。**本文件自包含** —— 你手上只有这份 + 总蓝图，没有撰写者的对话历史。
> **风险等级**：中（只读游戏内存，不改游戏文件）
> **执行位置**：主仓（串行）。本任务无 git 仓库，不涉及并行副本。
> **前置**：`BLUEPRINT-总蓝图.md` 已读；`BASELINE.txt` 已读；管理员会话；游戏进程在跑。
> **文档规范**：`../methodology/BLUEPRINT-撰写规范.md` §6.4.3（FAST 阶段蓝图六项）

---

## 2026-11-27 执行纠正（下文原描述保留作历史）

本轮三次扫描未取得有效明文，依§五停止；未进行Frida。记录见 `../../../自维护/P1-执行报告.md`。现行脚本命令为 `python grab3.py --pid PID --rounds 3`；推流为 `python derive_stream.py --target pool --sample SAMPLE`（语言表选lang），输出默认p1-前缀，避免覆盖旧无效产物；闭环需要disk、plain、stream三个位置参数。

原“脚本已正确对齐”曾错，现已修正：先把正文第i字节的流写到绝对索引 `(4120+i)%4096`，再按p%4096取流。闭环相等仅证明可逆，不独立证明流正确；须联合独立运行时明文、非零周期、完整样本匹配、UnityFS与解析验收。连续样本从文件头开始时，至少需12312字节（4120+8192）才能验证两个正文周期。前64字节只是候选锚点，不保证唯一文件。

## 一、施工要点

### 0. 背景（三十秒读懂）

文本池 `.res/raw_base_package/BundleFiles/z5xzl3cg6ao0ilpbzykexg.r`（133,622,104 字节）有一层外层加密：

```
文件 = 4120 字节头（不加密） + 正文，正文 = 明文 XOR 4096 字节周期流
```

我们**没有**这把 key（静态搜了 4.4 亿次也没中），但 XOR 是对称的 ——
**只要在游戏运行时捞到「解密后的明文」，就能反推出流：流 = 明文 ⊕ 磁盘密文**。有了流，读写这个文件全部成立。

### 1. 前置检查（缺一不可，缺了就停）

```powershell
# 1.1 必须是管理员（期望：ADMIN）
net session >nul 2>&1 && echo ADMIN || echo NOT_ADMIN

# 1.2 ACE 服务必须是 STOPPED（否则 OpenProcess 报 err 5）
sc query 'AntiCheatExpert Protection' | Select-String STATE

# 1.3 游戏进程必须在跑（记下 PID）
tasklist /FI 'IMAGENAME eq AzurPromiliaJP.exe' /FO CSV /NH
```

> 注：上面 `sc query` 的参数实际要用英文双引号（`sc query "AntiCheatExpert Protection"`），
> 文档里为了可复制改成了单引号；`tasklist /FI` 同理，若单引号不生效就换回双引号。

**1.3 拿不到 PID → 停下，让人启动游戏（对应 H-01），不要自己启动 exe。**

### 2. 抓明文（核心步骤，顺序敏感）

现有脚本 `自维护/grab3.py` 需先按下面三点修好，**再**运行。改它的顺序不能颠倒：

| # | 要修的点 | 为什么 |
|---|---|---|
| 2a | **只扫 `mbi.Type == MEM_MAPPED`** 且 `size >= 8MB` 的区域 | 文本池走内存映射文件（MMF）。全量扫 6 GB 要 40 秒，MMF 窗口早关了；只扫 MAPPED 区一轮 2–3 秒 |
| 2b | 命中地址必须写成 `chunk_start - len(tail) + i` | 上一版写成 `base + off - len(tail) + i`，`off` 已自增 → 地址偏出几百万字节，结果读到 0 字节（这是上一轮失败的直接原因） |
| 2c | 命中后**先判据再 dump**：比较内存块 `[4120:4120+256]` 与磁盘 `[4120:4120+256]`；**相同 = 密文映射（没用），不同 = 明文副本（立刻整块拷走）** | 上一轮没做这一步，把密文映射当成明文，白 dump 了 24 MB |

**签名**：用磁盘文件**前 64 字节**。为什么是 64 字节而不是魔数：外层这 4120 字节头**明文存盘**，解密后仍然一字节不变，所以它是可靠锚点。

循环策略：每轮扫完 → 未命中就 `sleep 3` 再扫；最多 40 轮（约 2 分钟）。命中即 dump 到 `自维护/pool_mem.bin`。

```powershell
cd D:\蓝色星源\自维护
python grab3.py
# 期望输出形如：{ hit: 0x..., dumped: 133622104, plain_like: true }
```

### 3. 反推流并验证周期

```powershell
python derive_stream.py
# 期望：period_ok 为 true，且 自维护/mmap-stream.bin 落盘（正好 4096 字节）
```

**注意**：流的对齐原点是 `4120 % 4096 = 24`，即正文第一字节用 `stream[24]`，不是 `stream[0]`。
现有 `derive_stream.py` 已按 `p % 4096` 处理，**不要改成从头对齐**。

### 4. 全文件解密 + 三层验证

```powershell
python derive_stream.py            # 它已含全文件解密，产出 自维护/pool_decrypted.r
python -c 'd=open("pool_decrypted.r","rb").read(4136); print(d[4120:4127])'   # 期望 b'UnityFS'
python inspect_bundle2.py pool_decrypted.r                                     # 期望 objects > 0
```

### 5. 闭环（最关键的一步，别跳）

用同一条流把 `pool_decrypted.r` 重新加密，和磁盘原文件**逐字节比对**。
写成脚本 `自维护/verify_closure.py`（比一行 python -c 可靠）：

```python
# verify_closure.py：读 mmap-stream.bin + 磁盘密文 + 明文，重新加密后比 sha256
import hashlib, sys
disk = open(r'D:\\data\\YostarGames\\AZUPRO_JP\\AzurPromiliaJP_Data\\.res\\raw_base_package\\BundleFiles\\z5xzl3cg6ao0ilpbzykexg.r','rb').read()
plain = open('pool_decrypted.r','rb').read()
S = open('mmap-stream.bin','rb').read()
assert len(S) == 4096
out = bytearray(disk[:4120])
for p in range(4120, len(plain), 4096):
    chunk = plain[p:p+4096]
    off = p % 4096
    mask = (S[off:] + S[:off])[:len(chunk)]
    out += bytes(x ^ y for x, y in zip(chunk, mask))
print(hashlib.sha256(bytes(out)).hexdigest() == hashlib.sha256(disk).hexdigest())
```

> 🔴 这一条成立，才证明「流」是完备的（不只解密得开，还能原样加回去）。**没有它，P3 重打包就是赌。**

### 6. 对语言表重复一次

把上面 2–5 的目标从 `z5xzl….r`（133,622,104）换成 `fcl0wx….r`（28,840,170），
输出改名 `lang_plain.bin` / `lang-stream.bin` / `lang_decrypted.r`。**流是不同的**（每个文件 header 不同 → 派生的流不同）。

### 7. 若抓不到（3 轮不中）→ 转 frida

> **【R2 续做方案 · 2026-11-27 第 1 轮后补充】** 第 1 轮已完成 3 轮 MAPPED 扫描（每轮 0.5 GiB，共 1.5 GiB），
> 只得到 2 个密文映射 + 1 个周期不匹配候选，无有效明文。续做按下面顺序，**不要重复第 1 轮的做法**：

| 步 | 动作 | 判据 | 为什么 |
|---|---|---|---|
| R2-1 | **先打分母**：统计该进程中所有 `MEM_MAPPED` 区与 `MEM_PRIVATE` 区的总字节数，写进日志 | 输出两个数字 | 第 1 轮只报「扫了 0.5 GiB/轮」，没有总数，无法区分「扫完没找到」与「根本没扫到」 |
| R2-2 | 逐轮扫 `MEM_MAPPED`（3 轮，每轮 ≤ 3 秒） | 命中判据见下 | 窗口短，必须边扫边抓 |
| R2-3 | 改扫 `MEM_PRIVATE`（2 轮，允许较慢） | 同上 | 若游戏是「映射磁盘 + 读时解密到堆」，明文只在堆里 |
| R2-4 | 仍未中 → **frida hook** `kernel32!MapViewOfFile` 与 `kernel32!CreateFileMappingW`，句柄有效期内 `Memory.readByteArray` 落盘 | 得到 ≥ 8 MB 且偏移 4120 为 `UnityFS` 的样本 | M5 已授权 |

**R2 命中判据（三条同时成立，缺一不可）**：

```
1) mem[addr+4120 : addr+4127] == b'UnityFS'     # 正文已解密
2) mem[addr : addr+64]      == disk[0:64]        # 是同一个文件（头不加密，密文映射也会过第 1 条之外的签名）
3) 从 addr 起可连续读 >= 8 MB                    # 排除碎片
```

**每个候选都要落一行诊断**（第 1 轮欠的账）：地址 / 可读长度 / `[4120:4127]` 原文 / `[:64]` 是否等于磁盘 / 判定（密文映射 / 明文 / 周期不匹配）。
`0xb29120000` 那个 PERIOD_MISMATCH 必须补一次诊断 —— 它是目前唯一「不是密文映射」的地址。

**旧产物处理**：`pool_decrypted.r`（133,622,104 字节）、`mmap-stream.bin`（4096 字节）经复核确认为**无效**（正文头为乱码，非 UnityFS），
不要再当作成果引用；重做时必须用新文件名（`p1-` 前缀），禁止覆盖后冒充。

frida 17.28.0 已装，无需重装。用 frida attach 到 PID，hook `kernel32!MapViewOfFile` 与 `kernel32!CreateFileMappingW`，
在返回句柄后立刻 `Memory.readByteArray(base, size)` 落盘。**这一步只在第 2–3 步失败后才做，不要提前上。**

## 二、要实现的功能

| 编号 | 功能 | 自动验证 | 人工验证 | 档 |
|---|---|---|---|---|
| F-01 | 从运行中的游戏进程 dump 出文本池明文 | A-01 / A-02 | H-01 | **M**（机器判不了「人有没有真的把游戏开到主界面并让表数据加载完」，进程存在 ≠ 已加载） |
| F-02 | 由明文反推 4096 周期流 | A-03 | — | O |
| F-03 | 用流解密整个文件并可被 UnityPy 解析 | A-04 / A-05 | — | O |
| F-04 | 闭环：重新加密后与磁盘逐字节一致 | A-06 | — | O |

## 三、成功判据

| # | 命令 | 期望值 | 失败处置 |
|---|---|---|---|
| A-01 | `python grab3.py` | `dumped` 等于 `133622104`（或 ≥ 8192 的连续切片且 `plain_like` 为 true） | 见 §一.7 转 frida；仍失败 → 停止条件 ① |
| A-02 | 比对 `pool_mem.bin[0:4120]` 与磁盘 `[0:4120]` | 完全相同 | 地址算错，回 §一.2b |
| A-03 | `python derive_stream.py` | `period_ok` 为 true，`mmap-stream.bin` 恰 4096 字节 | 抓到的不是同一文件的明文（版本不符）→ 停止条件 ② |
| A-04 | `pool_decrypted.r[4120:4127]` | `b'UnityFS'` | 流对齐错（检查 `4120 % 4096 == 24`） |
| A-05 | `python inspect_bundle2.py pool_decrypted.r` | `objects` > 0 | UnityFS 层还需 key → 先按 `自维护/bundle-key.txt` 设置 |
| A-06 | `python verify_closure.py` | `True` | 流不完整（dump 未覆盖整文件）→ 重抓更长区间 |
| A-07 | 语言表重复 A-01…A-06 | 全绿 | 同左 |

> **充分判据**：A-06（闭环 sha256 相等）—— 它同时证明「流正确」与「可逆」。
> **启发式**：A-05 的 `objects > 0` 只是代理指标（bundle 能解析 ≠ 解对了），必须由 A-06 交叉验证。

## 四、人工验证点

> 全部登记在 `HUMAN-人工验证台账.md`，一个环节一行。本蓝图**不另开作业单或回执**。

- **H-01（C · M · H-F，阻塞）**：人把日服游戏启动到**主界面并保持 ≥ 60 秒**（不要进战斗、不要关窗口）。
  期望：`tasklist` 能看到 `AzurPromiliaJP.exe`，内存占用 > 3 GB（表数据已加载）。
  为什么是 M：机器判不了「表数据是否真的加载进内存」—— 进程存在与「已进主界面」不等价。
- **H-02（B · O · H-B，不阻塞）**：抓取完成后，人启动游戏看一眼**中文是否仍正常显示**（回归确认，防取证时误伤）。
  期望：主界面/剧情仍是简体中文，由人判 ✅ / ❌。
- **不需要人做的**：不要让人重算哈希、不要让人替你跑脚本 —— 那些是 A 类判据。

## 五、停止条件

出现任一情况**立即停下并报告**，不许自行绕过：

1. ~~**3 轮 MMF 扫描（约 6 分钟）都未命中** → 停下，报告已扫描的 GB 数与命中候选，等撰写者决定是否上 frida。~~
   **【T3 修正 2026-11-27 · 现行】** 3 轮 MAPPED 未中 → 转扫 2 轮 `MEM_PRIVATE` → 仍未中 → **直接上 frida**（M5 已授权，不再等待中间裁决）。与 §一.7 口径一致。
2. **抓到的明文与磁盘对不上**（前 4120 字节不等，或流周期不成立）→ 游戏加载的不是当前磁盘版本，停下核对游戏版本与汉化状态。
3. **`OpenProcess` 返回 err 5** → ACE 被重新加载了，停下报告，让人重新停服务（不要在游戏运行时反复尝试）。
4. **游戏进程崩溃或异常退出** → 立即停止一切扫描，保留 `grab-log.txt`，报告。

## 六、回退

**一句话**：本 Phase 只读内存、只写 `自维护/` 下的新文件，**不改游戏任何文件**；
出问题就删掉 `pool_mem.bin` / `lang_plain.bin` / `*_decrypted.r` / `*stream.bin` 即可，游戏与汉化不受影响。

（若中途停过 ACE：重新打开启动器并启动一次游戏，ACE 服务与驱动会自行重装。）