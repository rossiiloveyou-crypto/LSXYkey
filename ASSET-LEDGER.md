# 汉化资产台账（payload 实测）

校验时间：2026-11-27T10:17:30.8844450+08:00

清单条目 **29** 个，全部与 `tools/*-deployment.json` 记录的 `size` + `target_sha256` 一致：**29 通过 / 0 失败 / 0 个未登记多余文件**。

> 结论：这份 payload 是完整、未被篡改的“译文成品仓库”，可以长期作为译文本体使用。

## jp_game（11 个文件，295.8 MB）

| 文件 | 大小 | 容器 | 作用 | target SHA256 |
|---|---|---|---|---|
| `.res/raw_base_package/BundleFiles/z5xzl3cg6ao0ilpbzykexg.r` | 127.4 MB | mmap 加密 | 文本字符串池 vstring（LRGB 体系的 pool） | `71716a383a9e629f…` |
| `.res/raw_streaming_package/BundleFiles/fcl0wxz2z6hoffogv4xgzw.r` | 27.5 MB | mmap 加密 | 语言表 LRGB1001（id→key→文本） | `756df348092dd466…` |
| `resources.assets` | 46.3 MB | 明文（其他容器） | Unity resources：启动/内嵌文案 | `4184dc249acb4af7…` |
| `StreamingAssets/.res/default_package/xlpsyuxnoz1cjmawi1wcxa.r` | 4.3 MB | 明文 UnityFS | default 包：字体/UI 文本 bundle | `4e7d11aa325aeb75…` |
| `StreamingAssets/.res/default_package/e5e4oijae8zliat91bgbw.r` | 4.3 MB | 明文 UnityFS | default 包：字体/UI 文本 bundle | `8092a24f6a32194e…` |
| `StreamingAssets/.res/default_package/awcxxitzquckttvmx0c5q.r` | 4.3 MB | 明文 UnityFS | default 包：字体/UI 文本 bundle | `ad66779022dbe55b…` |
| `StreamingAssets/.res/default_package/hqqoy0ojvzpggukcf5m85w.r` | 4.9 MB | 明文 UnityFS | default 包：字体/UI 文本 bundle | `a142dc9d21cb9997…` |
| `StreamingAssets/.res/default_package/rpgxilrqhjgj9am5g799fa.r` | 11.2 MB | 明文 UnityFS | default 包：字体/UI 文本 bundle | `c97b76ae9041ff92…` |
| `.res/default_package/BundleFiles/yr49bxop0f3reujfsmyfca.r` | 4.8 MB | 明文 UnityFS | 文本/界面 bundle（含字体与 UI 文案） | `b5370a3923e57a32…` |
| `StreamingAssets/.res/default_package/tqells6pca8ieju9qlbuw.r` | 4.8 MB | 明文 UnityFS | default 包：字体/UI 文本 bundle | `8a951720347c7d8a…` |
| `StreamingAssets/.res/static_package/6pq4a7hlp7zidu91dvvww.r` | 56.0 MB | 明文 UnityFS | 静态资源包 | `e186cb46f669fe19…` |

## tw_game（8 个文件，264.8 MB）

| 文件 | 大小 | 容器 | 作用 | target SHA256 |
|---|---|---|---|---|
| `.res/raw_streaming_package/BundleFiles/3iffxeedh2grvnbn2iag.r` | 35.6 MB | mmap 加密 | 语言表 LRGB1001（id→key→文本） | `620cb1c8dfa18da4…` |
| `.res/raw_base_package/BundleFiles/v0k2cafcxjxawklow6skg.r` | 132.5 MB | mmap 加密 | 文本字符串池 vstring（LRGB 体系的 pool） | `ae50e943e0405613…` |
| `.res/default_package/BundleFiles/owmxh3bjdhcwjoabqv67q.r` | 4.8 MB | 明文 UnityFS | 文本/界面 bundle（含字体与 UI 文案） | `6cd399da9632f351…` |
| `StreamingAssets/.res/default_package/a66pm5ie1rrjguuzlsyq.r` | 3.0 MB | 明文 UnityFS | default 包：字体/UI 文本 bundle | `0b9e1170f8aa432d…` |
| `StreamingAssets/.res/default_package/p4hifvtlpthiunufa1lslg.r` | 6.3 MB | 明文 UnityFS | default 包：字体/UI 文本 bundle | `e68c5a89e2e7f7f1…` |
| `StreamingAssets/.res/default_package/db0aboccfhk0ruhzeueydq.r` | 6.4 MB | 明文 UnityFS | default 包：字体/UI 文本 bundle | `3c41ba87a94b8af3…` |
| `StreamingAssets/.res/static_package/nkewfips4anrz2bqfjhpg.r` | 62.7 MB | 明文 UnityFS | 静态资源包 | `0ee7a720a92c3ca9…` |
| `resources.assets` | 13.6 MB | 明文（其他容器） | Unity resources：启动/内嵌文案 | `5c1af532a79dbae3…` |

## jp_launcher（1 个文件，68.1 MB）

| 文件 | 大小 | 容器 | 作用 | target SHA256 |
|---|---|---|---|---|
| `resources/app.asar` | 68.1 MB | 明文（其他容器） | Electron 启动器 app.asar | `4e4cf6c92463734b…` |

## tw_launcher（1 个文件，28.1 MB）

| 文件 | 大小 | 容器 | 作用 | target SHA256 |
|---|---|---|---|---|
| `resources/app.asar` | 28.1 MB | 明文（其他容器） | Electron 启动器 app.asar | `42a6240ba33f793c…` |

## jp_deblur（4 个文件，19.0 MB）

| 文件 | 大小 | 容器 | 作用 | target SHA256 |
|---|---|---|---|---|
| `.res/default_package/BundleFiles/vcnqp22wy61m2n1z1kyxrg.r` | 4.5 MB | 明文 UnityFS | 反虚化资源（去模糊） | `ec89daae74c4615b…` |
| `StreamingAssets/.res/default_package/6ffhq8vxxcxhajv2smenba.r` | 5.0 MB | 明文 UnityFS | 反虚化资源（去模糊） | `8f1e44219c451af2…` |
| `StreamingAssets/.res/default_package/f4izs5z5g3dowxewfbsww.r` | 5.0 MB | 明文 UnityFS | 反虚化资源（去模糊） | `1773f99f4a9861f6…` |
| `StreamingAssets/.res/default_package/vrvljtvqpritdz11tc6eg.r` | 4.5 MB | 明文 UnityFS | 反虚化资源（去模糊） | `0114ad665f640521…` |

## tw_deblur（4 个文件，19.5 MB）

| 文件 | 大小 | 容器 | 作用 | target SHA256 |
|---|---|---|---|---|
| `.res/default_package/BundleFiles/d3svzxgozq953wetzjanua.r` | 5.0 MB | 明文 UnityFS | 反虚化资源（去模糊） | `60f10aa4dc23b90a…` |
| `StreamingAssets/.res/default_package/s6ppge3l6q1q9htrof7qcq.r` | 5.0 MB | 明文 UnityFS | 反虚化资源（去模糊） | `c0db6b5c0d6ec9f1…` |
| `StreamingAssets/.res/default_package/tsn5bfvm7hx6csi1reyrya.r` | 4.5 MB | 明文 UnityFS | 反虚化资源（去模糊） | `c6119cc527651c41…` |
| `StreamingAssets/.res/default_package/wf4ksai7xalfafyxycu1g.r` | 5.0 MB | 明文 UnityFS | 反虚化资源（去模糊） | `5665f4e2012f8574…` |

## 关键结论

- 只有 **4** 个文件是 mmap 加密，其余全部可以直接用 UnityPy / asar 工具读取：
  - `jp_game/.res/raw_base_package/BundleFiles/z5xzl3cg6ao0ilpbzykexg.r`（127.4 MB）
  - `jp_game/.res/raw_streaming_package/BundleFiles/fcl0wxz2z6hoffogv4xgzw.r`（27.5 MB）
  - `tw_game/.res/raw_streaming_package/BundleFiles/3iffxeedh2grvnbn2iag.r`（35.6 MB）
  - `tw_game/.res/raw_base_package/BundleFiles/v0k2cafcxjxawklow6skg.r`（132.5 MB）
- 也就是说：**译文库导出只卡在这 4 个文件上**，其余文本（字体包、UI bundle、启动文案、启动器界面）现在就能直接提取。
- 这 4 个文件的明文等于全部译文的主体（约 47 万行语言表）。
