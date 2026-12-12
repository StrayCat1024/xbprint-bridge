# 任务：USB 打印链路取证 + ESP32-S3 打印桥可行性验证

> 这是一份交给“另一台电脑上的 DSH”的完整任务书。请先读完「现实约束」再动手，那里有一个会让人白干的坑。

## 一、背景（你需要知道的全部上下文）

- 打印机：**HP DeskJet Ink Advantage Ultra 2380**，USB 接口机型，页面描述语言为 **PCL3 GUI**（HP 低端喷墨，不支持 PCL5/PostScript，不支持 AirPrint/IPP）。
- 中间设备：**小白学习盒子 XB900WB**（南京功夫豆）。盒子 USB 接打印机，WiFi/蓝牙连家里网络，手机 App 通过云端下发任务，盒子把数据从 USB 吐给打印机。
- 已完成的取证（在另一台机器上做的，结论可直接采信）：
  - 盒子只开放 25/110/143/9100；9100 **不是裸 RAW 管道**，接受任意字节但从不转发、不回包、不断开。
  - 盒子不做 mDNS/SSDP 发现，不是 IPP 设备。
  - 手机 App（`com.xbxxhz.box` 4.54.2）在打印“测试页”时，**对盒子 IP 零连接、零 9100 流量**；只发出约 5.8 KB 的云端请求（`sretask.gongfudou.com`）。
  - 结论：手机端没有本地打印协议，链路是「手机 → 功夫豆云 → 盒子 → USB → 打印机」。
- 最终目标：做一个 **ESP32-S3 打印桥**，让自研 App 直接把打印数据发给 ESP32，ESP32 以 USB Host 驱动打印机，绕开盒子和云。

## 二、现实约束（先读，避免白干）

**“把 PC 插在两个 USB 之间做直通”这件事，普通 PC 做不到。**
PC 的 USB 控制器只有 Host 能力，没有 Device/OTG 能力，无法扮演“盒子”那一侧的 USB 主机对端。
可行的取证路线只有下面三条，按成本从低到高排列。

### 方案 A（推荐，成本最低）：抓 HP 官方驱动的输出
打印机直连 PC，装 HP 驱动，用 USBPcap 抓 **PC → 打印机** 的 USB 流。
理由：盒子的 USB 输出就是打印机原生 PDL；HP 驱动输出的也是同一套 PCL3 GUI。抓驱动即可拿到语言规格，不需要中间人。

### 方案 B（想拿“盒子真实输出”才用）：树莓派 4/5 做中间人
Pi 4 的 USB-C 口支持 OTG device 模式，USB-A 口是 Host：
- USB-C（device 模式，模拟打印机）← 接盒子的 USB 口
- USB-A（host）→ 接打印机
- 用 configfs + FunctionFS 透传，同时 `usbmon` / tcpdump 记录两侧
注意：需要自己写一个 gadget 透传程序，工作量中等。

### 方案 C：专用 USB 分析仪（Beagle USB 480 之类）
最省事但最贵，家用不划算。

**默认按方案 A 推进**；若用户明确要 B，再切。

## 三、阶段 1：环境准备

Windows 侧（方案 A）：
1. 安装 USBPcap（勾选安装时的 Wireshark 插件）。
2. 安装 HP DeskJet 2300 series 官方驱动（HP Smart 或离线驱动包均可）。
3. 设备管理器确认打印机出现在 USB 下，记下 VID/PID。
4. Wireshark 里应能看到 `USBPcap1/2/3` 接口。

先做一次**空载对照**：抓一次“打印记事本里的一行字”，再抓一次“打印一张纯黑方块”，两次对比，便于识别页面初始化与光栅化差异。

## 四、阶段 2：抓包规范

必须固定以下变量并记录，否则数据不可比：

| 变量 | 取值 |
|---|---|
| 纸张 | A4 |
| 分辨率 | 300 dpi 与 600 dpi 各抓一次 |
| 颜色 | 灰度 / 彩色各抓一次 |
| 内容 | ①纯文本一行 ②100×100 黑方块 ③全页 50% 灰 |
| 驱动 | 记录驱动版本号 |

抓包时只保留 bulk OUT 端点数据，控制传输单独存一份（含设备描述符、字符串描述符、GET_DEVICE_ID 之类的厂商请求）。

产出：`*.pcapng` + `descriptors.txt`。

## 五、阶段 3：解析要求

1. 列出设备描述符：`bDeviceClass`、接口数、端点地址与 `wMaxPacketSize`。
2. 提取 bulk OUT 的完整字节流（按 URB 顺序拼接），存成 `stream.bin`。
3. 识别 PCL3 GUI 命令，至少覆盖：
   - `ESC E` 复位、`ESC %-12345X` UEL
   - `ESC &l#O` 纸张方向、`ESC &l#A` 纸张尺寸
   - `ESC *t#R` 分辨率、`ESC *r#A` / `ESC *rB` 光栅起止
   - `ESC *b#M` 压缩模式、`ESC *b#W` 行传输、`ESC *b#V` 平面传输
   - `ESC *v#A` 颜色平面、`ESC *v#S`/`ESC *v#T` 平面选择
4. 判断压缩算法（PCL 的 mode 0/1/2/3，mode 2 是 TIFF PackBits 变体），给出实测压缩比。
5. 统计：一页 A4/300dpi 单色的实际字节数、行数、每行字节数、总耗时。

产出：`PROTOCOL.md`（命令结构 + 一份最小可打印样例的 hex dump）+ `stream.bin` + 各场景 pcap。

## 六、阶段 4：ESP32-S3 桥的设计约束（供后续固件用）

硬件：
- **ESP32-S3-WROOM-1 N16R8**（16 MB Flash / 8 MB PSRAM）。**不要买无 PSRAM 的版本。**
- USB 走 **OTG Full Speed（12 Mbps）**，用 ESP-IDF 的 `usb_host` 库做 Host，驱动打印机。
- microSD 走 SDMMC 4-bit（比 SPI 快得多）。

数据流：
```
手机 App（渲染 PDF → 300dpi 1-bit 点阵）
   │  WiFi / TCP 自定义帧
   ▼
ESP32-S3（流式解帧 → 转 PCL3 GUI 命令 → USB bulk 推送）
   │  USB OTG FS
   ▼
HP 2380
```

关键约束：
- **禁止整页缓存**。按行（或按带宽 16–64 KB 的块）流式转发，边收边发。
- 必须实现背压：打印机 USB 写满时阻塞读取网络，不能丢包。
- 帧格式建议：`MAGIC(4) | TYPE(1) | SEQ(4) | LEN(4) | CRC32(4) | PAYLOAD`。
- 断点续传依赖 SD 卡：作业落盘后再逐块发送，失败可重发。
- 一页 300dpi 单色 A4 ≈ 1.1 MB 原始，RLE 后通常 100–400 KB；12 Mbps 下秒级完成。**带宽不是瓶颈，内存管理才是。**

## 七、验收标准

- [ ] 有 `stream.bin` 且能被还原成可再次发送给打印机的合法作业（用 Python 直接 `open('\\\\.\\USB001', 'wb')` 或 Linux `/dev/usb/lp0` 重放，能出纸）
- [ ] `PROTOCOL.md` 能让另一个人不看原始数据也实现一个 PCL3 GUI 生成器
- [ ] 明确给出“一页 A4/300dpi 单色”的字节数与耗时基线

## 八、纪律

- 只在个人设备上做，产物不外发、不上传。
- 抓包机不要装无关软件，避免污染 usbmon 数据。
- 每一步的原始文件（pcap、bin、日志）都要落盘留档，命名带日期与场景。
## 附录 A：为什么“两个 USB 口直连”在普通 PC 上不成立

- USB 2.0 物理层只有 `VBUS / D- / D+ / GND` 四线，**没有独立的收/发引脚**。D+/D- 是半双工差分对，方向由主机调度（主机发 token，设备应答）。
- 把一个口的 D+/D- 并到另一个口，等于两个 Host 同时驱动同一对差分线：总线冲突、无法枚举，且有损坏端口的风险。
- “装驱动”只改变主机与设备之间的协议解释，**不能把 Host 控制器变成 Device 控制器**。
- 台式机/笔记本的 xHCI 控制器、Ubuntu 上的 `xhci_hcd`，都没有 device 模式。
- Pi 5 的 USB-C 仅供电；Pi Zero 2 W 只有一个数据口，无法同时 host + device。

## 附录 B：可行的三种“隧道”取证

### B1. 树莓派 4（推荐，能拿盒子原件）
- USB-C 口（dwc2，OTG）配置为 **device**，模拟打印机，接盒子的 USB 口；
- USB-A 口为 **host**，接真打印机；
- 用 configfs + FunctionFS 写一个透传程序，两侧同时用 `usbmon` 记录；
- 需要处理：盒子发来的控制请求要转发给打印机、打印机对 `GET_DEVICE_ID` 的回应要回给盒子。**这是一个小型 USB 代理，不是简单的 bytes relay。**

### B2. 双 ESP32-S3 对桥（成本最低，且能复用为最终固件）
- A 板：TinyUSB 实现 **device** 侧，伪装成 HP 2380 的 USB 描述符（VID/PID/接口类照抄），接盒子；
- B 板：ESP-IDF `usb_host` 实现 **host** 侧，接真打印机；
- 两板之间走 SPI（或 UART 高速），A→B 透传 bulk OUT，B→A 回传控制响应；
- 每块板挂 SD 卡做旁路记录，事后导出为 bin。
- 风险：控制传输的时序敏感，需要做超时与重试；先做“只读旁路”（不打断链路）更稳妥。

### B3. 硬件 USB 分析仪
- 如 Beagle USB 480 之类，串在中间被动抓包，不参与协议；
- 最省心、最贵，且只能抓不能代理。

## 附录 C：能力分工（避免在错误的地方较劲）

| 环节 | 由谁完成 |
|---|---|
| PDF 解析、字体、矢量、透明、色彩 | 手机（Android PdfRenderer / PDFium），**不要试图在 MCU 上做** |
| 页面光栅化（目标 DPI 的 1-bit 点阵） | 手机 |
| 点阵 → PCL3 GUI 命令编码 | ESP32-S3（或手机侧编码后 ESP32 只透传，二选一，建议后者更省 MCU） |
| USB 设备握手、流控、重传 | ESP32-S3 |
| 队列与断点续传 | ESP32-S3 + SD 卡 |

推荐把「点阵 → PCL3 GUI」也放到手机侧：ESP32 只做帧解析 + USB 推送，固件复杂度最低，也便于以后换打印机。
