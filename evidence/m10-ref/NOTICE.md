# 参考实现来源

本目录下的 `Mode10.cpp`、`Mode10.h`、`Compressor.cpp`、`Compressor.h` 取自
**HPLIP 3.22.10**（HP Linux Imaging and Printing）`printer/hpcups/`，用于与
HP 原厂驱动做**逐字节对齐**验证，不是本项目的代码，也不参与任何构建产物。

- 授权：GPL-2.0-or-later（以原文文件头为准）。
- `m10.cpp` / `m10t.cpp` 是把它包装成 CLI 的极简桩，用来 `m10le 2410 rows.raw out.bin`
  产出黄金字节流，再和 `Android/Bert.java` 的输出做 `cmp`（0 行差异 = 通过）。
- 编译必须带 `-DAPDK_LITTLE_ENDIAN`，否则 GetRed/GetGreen/GetBlue 通道顺序是反的，
  对比结果会全线错位、非常具有误导性。
