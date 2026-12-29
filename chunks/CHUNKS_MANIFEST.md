# CHUNKS_MANIFEST · givegpt.rar · base64 分块（4 块）

**目标文件**：`givegpt.rar`，21238 字节，SHA-256 `0f5cfaa71e20978735ddb3649ed50010c14db300b63d5f8466a528f98c5db96b`。
**拼法**：按 part01 → part04 顺序，把每个 `chunks/partNN.txt` 的全部文本原样（无换行、无空白）依次拼接，
得到 28320 个字符的 base64 串；`base64.b64decode(...)` 后应为 21238 字节且 sha256 一致。
每块长度是 4 的倍数，可单独解码。

| 块 | 字符数 | 文本 sha256 | 解码字节数 | 解码后 sha256 |
|---|---|---|---|---|
| `part01.txt` | 8000 | `caa0d33035f936b01847e5b9e4b2aec75b5a97f46d93f3f75ff84d2911cb75f3` | 6000 | `1ec4faa8cb9052bf8c21e12fed994a7f1614ab26912526645328ae8994199b2b` |
| `part02.txt` | 8000 | `7bd6ca1da06f4fedb6252a138632eee73dd1632f8247bf6c0512f4bfd39f56cd` | 6000 | `877c722c01da1e93158c82a2bb16574d866caab7a2a2d26b6b13f86a4f313a4d` |
| `part03.txt` | 8000 | `0113c44ab9d584ab2d74008f71010d1afb18c334f4f7fc4830f1c3490f06ffa5` | 6000 | `e2f5aa2a96893d5874365c23e0e7351519f112596ae681071add7dab65769faa` |
| `part04.txt` | 4320 | `0ed6e2dae88dee309d5db235c6be5d3c94446715b80e96d84ef622566f2c878b` | 3238 | `01abff872bf6347602d62364693070082adff1d0a4b347d4d790ece493db43b8` |

## 机器可读清单（JSON；顺序即拼接顺序）

```json
[{"part": "part01.txt", "chars": 8000, "text_sha256": "caa0d33035f936b01847e5b9e4b2aec75b5a97f46d93f3f75ff84d2911cb75f3", "decoded_bytes": 6000, "decoded_sha256": "1ec4faa8cb9052bf8c21e12fed994a7f1614ab26912526645328ae8994199b2b"}, {"part": "part02.txt", "chars": 8000, "text_sha256": "7bd6ca1da06f4fedb6252a138632eee73dd1632f8247bf6c0512f4bfd39f56cd", "decoded_bytes": 6000, "decoded_sha256": "877c722c01da1e93158c82a2bb16574d866caab7a2a2d26b6b13f86a4f313a4d"}, {"part": "part03.txt", "chars": 8000, "text_sha256": "0113c44ab9d584ab2d74008f71010d1afb18c334f4f7fc4830f1c3490f06ffa5", "decoded_bytes": 6000, "decoded_sha256": "e2f5aa2a96893d5874365c23e0e7351519f112596ae681071add7dab65769faa"}, {"part": "part04.txt", "chars": 4320, "text_sha256": "0ed6e2dae88dee309d5db235c6be5d3c94446715b80e96d84ef622566f2c878b", "decoded_bytes": 3238, "decoded_sha256": "01abff872bf6347602d62364693070082adff1d0a4b347d4d790ece493db43b8"}]
```

