# PCL3GUI 编码规格（实现说明 + 证据等级）

> 证据等级：
> **[实测]** 来自真机抓包或已在真机打印成功；
> **[参考]** 来自 HPLIP 3.22.10 的 hpcups 源码（Pcl3Gui.cpp / Pcl3Gui2.cpp / PrinterCommands.h）；
> **[待验]** 只能上真机打印才知道。

## 1. 作业结构 [实测 + 参考]

```
ESC E                                   作业复位
ESC %-12345X                            UEL，进 PJL
@PJL SET STRINGCODESET=UTF8
@PJL JOB NAME="..."
@PJL SET JOB NAME="..."
@PJL COMMENT="..."
@PJL SET USERNAME="..."
@PJL ENTER LANGUAGE=PCL3GUI
ESC E                                   进入语言后再复位
<页面 1..n>
ESC E
ESC %-12345X
```

## 2. 页面头 [实测]

真机抓到的页面头（driver_page.prn，54 674 字节，已打印成功）：

```
1B 26 6C 30 53                  ESC&l0S      单面
1B 26 6C 31 48                  ESC&l1H      进纸来源 1
1B 2A 6F 35 57 0D 03 00 03 EC   ESC*o5W...   介质子类型 0x03EC
1B 2A 6F 30 4D                  ESC*o0M      质量 0
1B 26 6C 32 36 41               ESC&l26A     A4
1B 26 6C 30 4D                  ESC&l0M      介质类型 0
1B 2A 6F 35 57 0B 01 00 00 00   ESC*o5W...   颜色模式 0
1B 26 75 36 30 30 44            ESC&u600D    水平 600dpi
1B 2A 74 36 30 30 52            ESC*t600R    垂直 600dpi
1B 2A 67 31 32 57 06 07 00 01   ESC*g12W     CRD format 6，12 字节
   00 00 00 00 0A 01 20 01
1B 2A 72 34 38 32 31 53         ESC*r4821S   光栅宽 4821 点 = 204.1 mm
1B 26 6C 2D 32 48               ESC&l-2H     介质预加载
1B 2A 72 31 41                  ESC*r1A      进光栅
1B 2A 70 32 34 32 59            ESC*p242Y    上边距 242 行
1B 2A 62 33 35 59               ESC*b35Y     再跳 35 行
<行数据>
1B 2A 72 43 0C                  ESC*rC + FF
1B 45 1B 25 2D 31 32 33 34 35 58
```

注意：整份驱动输出在开头还有 **11 000 个 0x00**（驱动的前导填充）。我们的实现不写它，
若真机对缺这段有意见，可用 `xbtool.py job ... --lead-zeros`（见 `pcl3gui.job_bytes(leading_zeros=)`）补上。

## 3. CRD 两种格式

**format 2**（[参考]，hpcups 用这个）：
```
ESC*g<n>W  02 <planes> [resX(2) resY(2) levels(2)] * planes
单色 600dpi: 02 01 02 58 02 58 00 02      → g8W
```

**format 6**（[实测]，真机抓到的 12 字节；与 hpcups 的 crd_sequence_color 完全一致）：
```
ESC*g12W  06 07 00 01 00 00 00 00 0A 01 20 01
（字段含义按 hpcups 注释：fmt=6, SP=7, 分量数=1, HorzRes=0, VertRes=0,
  compr=0x0A, orient=1, bits=32, planes=1；compr=0x0A 很可能就是"用 10 号压缩"）
```

因为 format 6 里的 `compr` 字段存在，真驱动的行数据很可能既不是 mode 2 也不是
我们实现的 mode 9，而是打印机私有的差量格式（见 §5）。

## 4. 行数据

每行：`ESC*b<len>W` + len 字节（单色只有一个平面，永远是 `W`）。
`len = 0` 表示"与上一行相同"（差量语义）。

我们的三种实现：

- **mode 0**（不压缩）：`len = 603`，行内容就是 1-bit 位图，1 = 有墨，MSB 在左。
- **mode 2**：PackBits 变体。首字节 ≥0x80 表示重复 `256-首字节` 次，后跟 1 字节值；
  首字节 ≤0x7F 表示后跟 `首字节+1` 个原始字节。
- **mode 9**：按 hpcups `Mode9.cpp` 的位格式实现：
  ```
  普通替换  bit7=0: bits6..3 = 相对偏移(0..14, 15=扩展)，bits2..0 = 替换字节数-1(7=扩展)
  重复替换  bit7=1: bits6..5 = 相对偏移(0..2, 3=扩展)，  bits4..0 = 重复次数-2(31=扩展)
  扩展值：偏移 = 上限 + VLI；替换字节数 = 上限+1 + VLI
  VLI：累加字节直到遇到 <255 的字节；若末块恰为 255 则补一个 0x00 作终止
  ```

## 5. 真驱动的私有压缩（未解）

抓包统计：6020 行，其中 5671 行 `len=0`，349 行有数据，总载荷仅 12 017 字节。
同样的数据用 mode 2 大约要 60~230 KB，说明真驱动用的是更狠的差量编码，
每行只描述"与上一行相比改了哪几个字节"。

我们试过把 hpcups mode 9 的位格式直接套上去，349 行里一行都对不上，
所以**真驱动的位格式与 hpcups 的 mode 9 不同**（可能是 PCL3GUI 的 10 号压缩/32bit 变体）。
样例（第一行，23 字节）：

```
9f ff 21 00 00 00 ff ff ff ff ff ff ff ff ff ff ff ff ff ff ff ff 81
纯黑页的第一行（同为 23 字节）：
87 00 00 00 ff ff ff ff ff ff ff ff ff ff ff ff ff ff ff ff ff ff de
```

这也解释了为什么软件必须提供"多编码组合探测"：真机上一页一页试，比在这里猜格式靠谱。
如果 mode2 与 mode0 都被拒，下一步才是继续解这个私有格式（需要更多不同内容的真机抓包）。

## 6. 打印机的状态

- `GET_PORT_STATUS`（类请求 0xA1/01，wIndex=接口号）返回 1 字节；
  DeskJet 2300 实测 `0x18` = notError(bit3)+selected(bit4)，paperEmpty(bit5)=0。
- 它对 `@PJL INFO STATUS` 的 bulk IN 查询**不回话**，所以别指望文本状态。
- 往**接口 0 / 端点 0x01** 发数据会"成功但静默丢弃"，打印必须走**接口 1 / 端点 0x08**（这是桥的固件负责的，上位机不用管）。
