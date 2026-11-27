# ⚡ FAST · P2.1 施工蓝图：恢复文本池 173 万条条目的读写语义

> **执行者**：agent。本文件自包含。
> **风险等级**：低（只读原文件，产物写 `自维护/`）
> **执行位置**：主仓。前置：P2 已完成（外层 key/IV/公式已取得）。
> **文档规范**：`../methodology/BLUEPRINT-撰写规范.md` §6.4.3

---

## 一、施工要点

### 0. 已经有的东西（别重做）

| 项 | 值 / 位置 | 来源 |
|---|---|---|
| 外层 AES key | `c622794f63860f3c6e18132e2f08892aff235ae89110595c1f1e3092c81cf297` | P2 |
| 外层 IV | `9774562a1898c9f71b4a3a0af29edfeb` | P2 |
| 索引公式 | `明文[p] = 密文[p] XOR K[(p + K[(p>>12)&255]) & 4095]`（p 为文件绝对位置，从 4120 起） | P2 / J-05 |
| 解密后的池 | `自维护/p2-output/pool-body.bin`（133,617,984 B，已去 4120 头） | P2 |
| 解密后的语言表 | `自维护/p2-output/lang-decrypted.mmap`（28,840,170 B，含头） | P2 |
| 池结构实测 | `hash_size=26183186`、`start=26187306`、`offset_start=26187326`、`string_start=33122826`、`count=1733875`、**`base=4120`** | 撰写者复核 |
| 现成规格 | `_src/Azur-Promilia-Chinese-Translation-Script-main/CRC工具/resource_decode/vstring_pool.py`（读）与 `rebuild_vstring.py`（重建） | 作者源码，**同一格式** |

> 🔴 **格式关键**：`vstring_pool.py` 的 `data` 是**去掉 4120 头的正文**（因为它读 `data[0:4]` 当 `hash_size`）。而里面的偏移值是**原文件绝对偏移**，所以处处要 `- base`（`base=4120`）。作者代码里直接 `assert self.base == 4120`，我们已经符合。

### 1. 读懂池布局（三条区）

```
body[0:4]                     hash_size (u32)  = 26,183,186
body[hash_size : +20]         total, start, offset_start, string_start, count   （5 × u32）
body[offset_start-base : ...] 偏移表：count 个 u32，每个是「该条字符串在文件里的位置」
body[start-base : ...]        字符串区起点（每条：u32 长度 + UTF-8 字节；长度 < 0 表示空/无效）
body[hash_start : ...]        哈希索引区：capacity 个桶，每桶 = u32 条数 + n×(u64 hash, i32 key)
```

### 2. 先把「读」跑通

```powershell
cd D:\蓝色星源\自维护
python p21_pool_read.py --body p2-output/pool-body.bin --sample 200
```

脚本要做的事（照 `vstring_pool.py` 抄，不要自创）：

1. 读 `hash_size`，再读 5 个 u32（`total/start/offset_start/string_start/count`），断言 `start - hash_size == 4120`
2. 实现 `location(key)`：`p = u32(body, offset_start - base + key*4) - base`；`n = i32(body, p)`；返回 `(p, n)`
3. 实现 `get(key)`：`n < 0` → 空；否则 `body[p+4 : p+4+n].decode('utf-8')`
4. 统计：成功解码数 / 空条目数 / 解码异常数；打印前 5 条非空文本

**期望**：`count = 1,733,875`；抽样 200 条里 ≥ 190 条能解出非空 UTF-8 文本，且文本里有日文假名或汉字。

**若大量 UnicodeDecodeError**：说明 `location` 的 `- base` 少加或多加了一层，回第 1 步核对 `base`。

### 3. 打通「语言表 → 池」的映射

语言表是 LRGB1001 行表（`id:int64, key:int32`），`key` 就是池索引。参考作者 `parse_language_tables.py`。

```powershell
python p21_lang_map.py --lang p2-output/lang-decrypted.mmap --pool p2-output/pool-body.bin --take 20
```

**判据**：能打印出 `表名 / id / key / 文本` 四列，且文本是日文（当前游戏是汉化版，池里应是**中文**——这点很重要，见下）。

> ⚠️ **注意池的来源**：`pool-decrypted.mmap` 是从**游戏当前安装的文件**解出来的，而当前安装的是**汉化版**（payload 覆盖过）。所以池里很多条目已是中文。
> 这反而是好事：说明「中文能塞进池」，且长度一定放得下。做写入测试时请**挑一条已是中文的**来改，不要动日文条目。

### 4. 再做「写」

写入分两种，先做简单的：

| 情形 | 做法 | 判据 |
|---|---|---|
| **等长改写**（推荐先做） | 替换 `body[p+4 : p+4+n]` 的字节，新串 UTF-8 长度**必须等于** n | 重算 SHA256 后，除这几字节外全文不变 |
| 变长改写（暂不做） | 要重排字符串区、改 offset 表、重建哈希桶 | 留给后续 Phase，本轮明确不做 |

```powershell
python p21_pool_write.py --body p2-output/pool-body.bin --key <抽样得到的某个 key> --text "测试" --out pool-body-patched.bin
```

**长度不够时不要截断硬塞**，直接换一条更长的中文条目；本 Phase 不解决「空间不足」问题。

### 5. 端到端回环（本 Phase 的真正出口）

```powershell
# 用 P2 的加密公式把改过的 body 重新加密回 .r（不改 4120 头）
python p21_reencrypt.py --src "<游戏>\.res\raw_base_package\BundleFiles\z5xzl3cg6ao0ilpbzykexg.r" --body pool-body-patched.bin --out pool-patched.r
# 再解回来验证
python p21_roundtrip_check.py --disk pool-patched.r --expect-key <key> --expect-text 测试
```

**三条同时成立才算过**：

1. `len(pool-patched.r) == 133622104`（长度不变）
2. 重新解密后，目标 key 处的文本 = 新值，**其余所有 key 的文本与改前完全一致**（逐条比对）
3. 除目标字符串占用的字节外，全文其余字节与改前文件相同（`difflib` 或逐字节 diff 只允许 1 段差异）

### 执行复核补注（P2.1已完成）

曾错、已修正：上述布局中的start是20字节字符串表头，实际字符串数据区为string_start；读取始终按offset表定位。语言标识jp不代表文本仍为日文，前20个映射样本为中文，池中另有日文与非自然语言资源串。等长改写保留旧哈希桶，本轮仅证明numeric key读取一致，未证明按新文本hash反查。依据PHASE-2.1-完成报告.md D-01—D-03。CLI回环现需显式--src原始密文路径，以便比较完整原文件；复跑验收使用--out-dir新目录。

## 二、要实现的功能

| 编号 | 功能 | 自动验证 | 人工验证 | 档 |
|---|---|---|---|---|
| F-01 | 按 VStringPool 布局读池条目 | A-01 / A-02 | — | O |
| F-02 | 语言表行 → 池文本的映射 | A-03 | — | O |
| F-03 | 等长改写单条并保持全文其余不变 | A-04 / A-05 | — | O |
| F-04 | 改写后重新加密，可再解回 | A-06 | — | O |

**本 Phase 无 M 档人工验证点**（不碰游戏目录、不启动游戏）。

## 三、成功判据

| # | 命令 | 期望值 | 失败处置 |
|---|---|---|---|
| A-01 | `python p21_pool_read.py --sample 200` | `count == 1733875` 且 `base == 4120` | 布局断言失败 → 回 §一.1 核字段 |
| A-02 | 同上 | ≥ 190/200 条非空 UTF-8；样本含汉字/假名 | 大量解码失败 → `- base` 算错 |
| A-03 | `python p21_lang_map.py --take 20` | 20 行 `表名/id/key/文本` 全部有值 | 行解析失败 → 对照 `parse_language_tables.py` 的 `read_rows` |
| A-04 | `p21_pool_write.py` 等长改写 | 新串长度与原串相等，且第 2–3 条判据成立 | 空间不足 → 换条目，不要截断 |
| A-05 | 逐字节 diff | 只允许目标串那一段不同 | 出现多处差异 → 写入越界 |
| A-06 | `p21_roundtrip_check.py` | 三条全过（长度 / 逐条文本 / 字节 diff） | 回 §一.5 |

> **充分判据**：A-06 的「逐条文本完全一致 + 仅一段字节差异」。它同时排除了越界、错位、长度算错。
> **启发式**：A-02 的成功率只是代理指标。

## 四、人工验证点

**无 M 档**。本 Phase 所有动作都在 `自维护/` 内，不写游戏目录。

## 五、停止条件

1. **`count` 或 `base` 与实测不符**（不等于 1,733,875 / 4120）→ 说明 `pool-body.bin` 不是你以为的那份，停。
2. **抽样解码成功率 < 50%** → 结构模型错了，停，不要靠试错硬凑。
3. **等长改写后全文出现多处差异** → 写入越界，回退到未改的 body 再查，**不得带着脏产物继续**。

## 六、回退

本 Phase 全部产物在 `自维护/`（`pool-body-patched.bin`、`pool-patched.r` 等）；删掉即可。
游戏目录**不写一个字节**。