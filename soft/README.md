# 净印打印桥 · 上位机软件（PC + Android）

把文档/图片编码成 **PCL3GUI**，通过 WiFi 发给已经跑通的 ESP32-S3 打印桥
（`192.168.4.1:9100`），由桥转给 HP DeskJet 2380。不需要电脑中转、不需要互联网、
不需要原来那个小白盒子。

```
手机/电脑  --WiFi-->  ESP32-S3 桥  --USB bulk OUT-->  HP 2380
           9102 作业仓            接口1 / 0x08
           （整包上传 + SHA-256 核对，再开打）
```

v1.4 起默认走 **作业仓**：整包先传进板子（≤ 4 MB 用 PSRAM，更大的落 SD 卡），
板子自己算 SHA-256 和手机/电脑对账，对上了才开打；**多份打印只传一次**，
份数由板子重复，手机发完就能走。老固件没有 9102 时自动退回 9100 逐页直发。

## 一分钟上手

板子两种连法都支持：① 自己开热点 `PCLBRIDGE`（密码 `12345678`，地址 `192.168.4.1`）；
② 接你家 WiFi，手机/电脑连同一个 WiFi。**两边都有「自动找板子」**，不用记 IP。

**手机（净印打印桥.apk）：**
1. 装 APK（v1.7.0，签名 CN=XBPrintBridge）
2. 点「自动找板子」→ 地址自动填好 → 点「检查」，看到「打印机就绪」
3. 选文字/图片/PDF 或内置测试页 →「打印」→ **先到预览页**（编号、页数、份数、网络）→ 再「打印」
4. 不想打的页可以删：主界面已选列表每条右边 ✕；PDF 多页在预览页「全部页」里逐页「✕ 删掉 / ↺ 恢复」
5. 连热点后系统弹「不可上网，是否切换」时选**不允许**

**电脑（净印打印桥.exe，双击即用）：**
1. 双击 `净印打印桥.exe`，「自动找板子」→「检查」
2. 左边选内容、右边看预览，选份数 →「打印」

**电脑：**
```powershell
python xbtool.py status --host 192.168.10.7   # 看板子和打印机状态
python xbtool.py print --text "你好"     # 打一段文字
python xbtool.py print --test-page       # 打内置黄金作业（一定能出）
python xbtool.py print --image a.jpg
python xbtool.py job --text "abc" -o a.prn --preview a.png
python xbtool.py ota firmware.bin        # 推固件
python xbtool.py log                     # 实时看板子日志
```

## 文件清单

| 路径 | 作用 |
|---|---|
| `pcl3gui.py` | 编码核心：文字/图片/PDF → 1-bit 行 → PCL3GUI 字节流（mode 0/2/9，CRD 2/6）；彩色走 300dpi RGB + CRD 6 |
| `bert.py` | HP Bert（Mode10）彩色压缩的编/解码，解码器用来验证真机抓包 |
| `xbtool.py` | PC 命令行：status / print / job / ota / log / modes |
| `job_inspect.py` | 拆解任意 .prn：命令骨架、还原位图、导出 PNG 预览 |
| `selftest.py` | 编码器自检（压缩闭环、作业往返、黄金作业结构比对） |
| `android/` | Android 工程（Java，离线 aapt2+javac+d8 构建，无 Gradle、无 AndroidX） |
| `dist/净印打印桥.exe` | 桌面版（tkinter 打包，双击即用，免装 Python） |
| `dist/xbtool.exe` | 命令行版打包 |
| `android/build/xbprint-bridge.apk` | 成品 APK（v1.7.0，首页/打印设置/设置 三个界面、颜色与铺满就地调节、整屏选页、作业仓上传哈希多份、300dpi 双平面彩色、宽图自动横版） |
| `assets/driver_page.prn` | 黄金作业（真 HP Windows 驱动输出，54 674 字节，实测能打） |
| `docs/PCL3GUI.md` | 编码规格与证据等级（哪些是实测、哪些还得试） |
| `docs/验收清单.md` | 逐条对照验收 + 本机已验证项 |
| `_fake_board.py` | 本地假板子（80 状态页 + 9100 收字节存盘），没硬件时联调用 |

## 关键：能不能出纸，取决于压缩方式

板子只做透传，页面内容必须由上位机编码成打印机认的 PCL3GUI。抓包显示
HP 的 Windows 驱动用的是一种**私有差量压缩**（行数据只有 23~93 字节，极省），
位格式没有公开文档；本软件提供三种可切换的实现：

| 方式 | 说明 | 风险 |
|---|---|---|
| **mode 2** | PackBits(TIFF) 压缩，PCL 标准，hpcups 对很多 PCL3GUI 机型就用它 | 首选，最可能直接可用 |
| mode 0 | 完全不压缩，每行 603 字节 | 文件大（A4 一页约 370 KB），但最不容易被解析器拒绝 |
| mode 9 | 按 hpcups `Mode9.cpp` 实现的差量压缩 | 只和我们的解码器闭环验证过，未上真机 |

**第一次连真机请按顺序试**（App 点「编码探测」会一次打 4 页，页眉印着当前组合；
PC 上 `python xbtool.py modes` 生成同样 4 个文件）：

1. mode2 + CRD2 ← 默认
2. mode0 + CRD2
3. mode2 + CRD6（CRD6 的 12 字节载荷与真机抓包逐字节一致）
4. mode0 + CRD6
5. 对照组：内置测试页（黄金作业）

哪一页字迹正常、比例正确，就把「连接与编码」选成那个组合，之后一直用它。

## 环境要求

- PC：Python 3.9+；渲染文字/图片需要 Pillow（`pip install pillow`，缺了仍可打 .prn 和测试页）。PDF 需要 pypdfium2 或 PyMuPDF。
- Android：8.0+（minSdk 26）。APK 已签名，可直接安装。

## 自检

```powershell
python selftest.py
```
应输出 5 行 `[ok]`：mode2 闭环、mode9 闭环、作业往返、黄金作业解析、页面头命令齐全。

## 已知边界

- **彩色已通**（v1.5，真机出纸确认）：CRD format 6 的**双平面**记录（`ESC*g20W`，K + RGB），
  每行先 `ESC*b0V`（黑平面，彩色图通常是 0 字节）再 `ESC*b<n>W`（RGB + Bert 压缩），
  半色调由打印机自己做。这套结构是从 hplip 的 `hpcups`（HP 自己的 Linux 驱动）离线生成的
  作业里逐字节对出来的，不再靠猜。黑平面目前发空，纯黑文字由打印机用 CMY 合成。
- **多页一页一份作业**：整包发容易卡在板子→打印机那一段，所以逐页发、页间 1.5 秒。

- 板子没有互联网（用户已给它插了 32 GB SD 卡，目前软件还用不上），App 不做任何联网/统计。
- 9100 是裸流，无应答无断点续传；帧协议已在 `Transport.java` 预留，等固件支持后勾选，失败自动回退裸流。
- 打印机状态只能靠 `GET_PORT_STATUS` 一个字节（bit3 notError / bit4 selected / bit5 paperEmpty），它不回 `@PJL INFO STATUS`。