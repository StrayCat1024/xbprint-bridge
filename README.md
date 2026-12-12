# 净印打印桥 · XBPrintBridge

让**老式 HP DeskJet**（PCL3GUI 系）重新能被手机直接打印：不用装驱动，不用联网，
不用原厂 App，也不用打印机自带的云服务。

配一个 **ESP32-S3** 做 USB 打印桥（自带 WiFi 热点），手机或电脑把文档编码成
打印机听得懂的 **PCL3GUI 字节流**，走 WiFi 递给桥，桥再通过 USB bulk 端点喂给打印机。

<p align="center">
  <img src="docs/img/android-print-settings.jpg" alt="打印设置：彩色、铺满、份数、打印" width="380">
</p>

<p align="center">
  <a href="https://github.com/StrayCat1024/xbprint-bridge/releases"><img src="https://img.shields.io/github/v/release/StrayCat1024/xbprint-bridge?label=release" alt="release"></a>
  <img src="https://img.shields.io/badge/device-HP%20DeskJet%202380-0b7285" alt="device">
  <img src="https://img.shields.io/badge/license-MIT-blue" alt="license">
</p>

## 下载

- [**最新发布**](https://github.com/StrayCat1024/xbprint-bridge/releases)：Android APK（约 193 KB）、Windows 桌面版 + 命令行版压缩包
- 源码直接用：`git clone https://github.com/StrayCat1024/xbprint-bridge.git`

## 能干什么

- **照片**：彩色 300dpi，HP 驱动同款双平面 CRD（`ESC*g20W`），半色调交给打印机自己算
- **PDF / 文档**：黑白 1-bit 600dpi，小而快，最省墨
- **文字**：直接在 App 里写，即时排版打印
- **宽图自动横版**：宽大于高时自动按横向排版，在手机里转 90° 再当普通竖版页发出去，
  打印机完全不需要支持旋转
- **多份、选页**：一次上传，份数由板子重复；PDF 可以逐页「不打 / 恢复」
- **作业仓**：整包先传进板子的 PSRAM / SD 卡，板子算 SHA-256 与发送端对账，
  对上了才开打，杜绝半截作业

## 它是怎么工作的

```
手机 / 电脑  ──WiFi──►  ESP32-S3 打印桥  ──USB bulk OUT──►  HP DeskJet
   PCL3GUI 编码          192.168.4.1:9102             接口 1 / 端点 0x08
                         （作业仓：整包 + SHA-256）
```

- 打印内容一律在客户端编码成 PCL3GUI（HP 的宿主端渲染格式），打印机只负责点阵输出。
- 光栅宽度上限是**实测的 2300 点 @300dpi（约 195 mm）**；超出部分打印机会**静默裁掉**，
  所以横版是把 297×195 mm 的内容在内存里顺时针转 90° 画进 2300×3508 的竖版光栅，
  而不是让打印机或桥去旋转。
- 彩色压缩用的是 HP 的 **Bert(Mode10)**，本项目里的 `Bert.java` / `bert.py` 与
  HPLIP 的 `Mode10::Process` **逐字节一致**（3508 行全等），照片才没有色块。

## 快速上手

### 手机（推荐）

1. 装 [`soft/dist/xbprint-bridge.apk`](soft/dist/xbprint-bridge.apk)（v1.7.0，约 193 KB，无 AndroidX、无 Gradle）
2. 手机连板子热点 `PCLBRIDGE`（密码 `12345678`），或让板子接入家里 WiFi
3. 打开 App →「自动找板子」→「检查」，看到「打印机就绪」
4. 选照片 / PDF / 文字 → 预览页调颜色、铺满、份数 → 打印


### 电脑

```powershell
python xbtool.py status --host 192.168.10.7   # 状态
python xbtool.py print --image a.jpg          # 打图片
python xbtool.py print --pdf doc.pdf          # 打 PDF
python xbtool.py print --test-page            # 内置黄金作业，一定能出
python xbtool.py job --text "abc" -o a.prn --preview a.png   # 只生成作业看结构
```

不打字体、不装驱动，跨平台纯 Python。

## 目录

| 路径 | 内容 |
|---|---|
| `soft/pcl3gui.py` | 编码核心：文字 / 图片 / PDF → PCL3GUI（mode 0/2/9，CRD 2/6，彩色 300dpi） |
| `soft/bert.py` | Bert(Mode10) 编解码，用来验证真机抓包 |
| `soft/xbtool.py` / `soft/xbgui.py` | 命令行 / 桌面版（tkinter） |
| `soft/job_inspect.py` | 拆任意 .prn：命令骨架、还原位图、导出 PNG |
| `soft/selftest.py` | 压缩闭环、作业往返、黄金作业结构比对 |
| `soft/android/` | Android 工程（Java，离线 aapt2 + javac + d8 构建） |
| `soft/docs/` | 使用说明、验收清单、PCL3GUI 规格与证据等级 |
| `evidence/m10-ref/` | HP 官方 Bert 实现（HPLIP，GPL-2.0），仅作对照 |
| `evidence/harness/` | 逐字节对齐用的 Java / C++ / Python 工具 |
| `evidence/probes/` | 早期摸协议的脚本（扫描、抓包、9100 直发） |
| `docs/img/` | 截图 |

## 已知边界

- 打印机可打印宽度 2300 点（195 mm），A4 短边 210 mm 的两侧各约 7.5 mm 打不了，这是硬件限制。
- 彩色固定 300dpi：600dpi 的 RGB 一页要几十 MB，桥的带宽（约 100–160 KB/s）传不动。
- 目前只在一台 **HP DeskJet 2380** 上验证过；理论上同代 PCL3GUI 机型通用，但没试。
- 板子固件是另一个工程，**不在本仓库**；本仓库是客户端 + 编码器。

## 授权

MIT，见 [LICENSE](LICENSE)。`evidence/m10-ref/` 下的 HPLIP 文件为 GPL-2.0-or-later，
仅作参考收录，见其 [NOTICE](evidence/m10-ref/NOTICE.md)。
