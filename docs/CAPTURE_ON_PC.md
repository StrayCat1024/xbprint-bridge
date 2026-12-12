# 在 Windows 上抓 HP 2380 的打印数据（USBPcap）

> 目标：拿到一页 A4 的完整 PCL3 GUI 字节流，作为 ESP32-S3 打印桥的规格依据。
> 全程不需要盒子，不需要中间人，只需要这台电脑 + 打印机 + 一根 USB 线。

## 0. 为什么这条路可行

- 盒子送给打印机的，是打印机原生 PDL（PCL3 GUI）。
- HP 官方驱动送给打印机的，也是同一套 PCL3 GUI。
- 所以抓“驱动输出”和抓“盒子输出”，拿到的语言是同一个；驱动那条路没有硬件门槛。

## 1. 装工具

1. **USBPcap**：<https://github.com/desowin/usbpcap/releases> 下载安装，安装时勾选 Wireshark 插件。
2. **Wireshark**：已装则跳过（本机已装）。
3. **HP 驱动**：HP Smart，或官网的 “HP DeskJet 2300 series” 离线驱动包。装完在「打印机和扫描仪」里确认能看到 2380。

## 2. 确认 USBPcap 接口

打开 Wireshark → 接口列表里应出现 `USBPcap1` / `USBPcap2` / `USBPcap3`。
逐个试：开始抓包后打印一页，哪个接口能看到 `USB` 协议且有大量 bulk 数据，就是它。

也可以命令行确认：

```powershell
& "C:\\Program Files\\Wireshark\\dumpcap.exe" -D
```

## 3. 抓三组对照数据

每次只改一个变量，文件命名带场景：

| 编号 | 内容 | 分辨率 | 颜色 | 文件名 |
|---|---|---|---|---|
| 1 | 记事本一行字 | 300 dpi | 灰度 | `text_300_gray.pcapng` |
| 2 | 100×100 纯黑方块 | 300 dpi | 灰度 | `block_300_gray.pcapng` |
| 3 | 同上 | 600 dpi | 彩色 | `block_600_color.pcapng` |

抓包操作：
1. Wireshark 选 USBPcap 接口 → 开始
2. 打印一页
3. 等纸完全出来、任务栏打印队列清空 → 停止 → 保存

## 4. 导出字节流

在抓到 pcapng 的目录执行：

```powershell
node C:\Users\38110\Documents\deepseek_harness\xb\extract_usb.mjs .\text_300_gray.pcapng
```

会生成 `text_300_gray.stream.bin`（按 URB 顺序拼接的 bulk OUT 数据）和一份 `.info.txt`（端点、包数、总字节、前 256 字节 hex）。

## 5. 判定标准

- `stream.bin` 开头应出现 `1B 45`（`ESC E` 复位）或 `1B 25 2D 31 32 33 34 35 58`（`ESC %-12345X` UEL）。
- 中段应出现 `1B 2A 74`（`ESC *t` 分辨率）、`1B 2A 72`（`ESC *r` 光栅）、`1B 2A 62`（`ESC *b` 行/压缩）。
- 如果全是 `1B 2A 62 xx 57` 交替，说明是未压缩单色行传输，最好的情况。

## 6. 把结果带回

把 `.pcapng`、`.stream.bin`、`.info.txt` 一起放回 `xb\out\usbcapture\`，我再做命令级解析。
