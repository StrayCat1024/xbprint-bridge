package com.xbprint.bridge;

import java.io.ByteArrayOutputStream;

/**
 * HP "Bert" 彩色光栅压缩（PCL3GUI2 / hpcups Mode10）。
 *
 * 打印机按 CRD 里声明的 compr=0x0A 解这份数据：每行 RGB（每像素 3 字节），
 * 相对上一行（种子行）做「照抄种子行 / 同色重复 / 原样像素」三类命令。
 *
 * 本文件是 hpcups prnt/hpcups/Mode10.cpp 的逐行移植（含全部边界细节），
 * 在 3508 行的整页照片上与该 C++ 实现输出**逐字节相同**，因此命令切分
 * 与 HP 驱动完全一致——这是打印机正确出图的前提。
 *
 * 注意两个容易踩的点：
 * 1) 颜色空间里蓝色最低位被固定为 0（hpcups 的 kWhite = 0x00FFFFFE）；
 * 2) 每行最后一个像素会临时改成「哨兵值」以便识别行尾，编码后复原。
 */
final class Bert {

    /** hpcups kWhite：蓝色最低位丢弃，所有像素按这个掩码参与编码。 */
    static final int KWHITE = 0xFFFFFE;

    private Bert() {}

    private static int[] work = new int[0];

    private static int px(int[] r, int i) {
        return r[i] & KWHITE;
    }

    private static int shortDelta(int pix, int seed) {
        int dr = ((pix >> 16) & 0xFF) - ((seed >> 16) & 0xFF);
        int dg = ((pix >> 8) & 0xFF) - ((seed >> 8) & 0xFF);
        int db = (pix & 0xFF) - (seed & 0xFF);
        if ((dr <= 15) && (dr >= -16) && (dg <= 15) && (dg >= -16) && (db <= 30) && (db >= -32)) {
            return ((dr << 10) & 0x007C00) | (((dg << 5) & 0x0003E0) | ((db >> 1) & 0x01F) | 0x8000);
        }
        return 0;
    }

    private static void vli(ByteArrayOutputStream out, int number) {
        do {
            int v = Math.min(number, 255);
            out.write(v);
            if (number == 255) out.write(0);
            number -= v;
        } while (number != 0);
    }

    private static void emitPixel(ByteArrayOutputStream out, int[] cur, int[] seed, int idx) {
        int d = shortDelta(px(cur, idx), px(seed, idx));
        if (d != 0) {
            out.write((d >> 8) & 0xFF);
            out.write(d & 0xFF);
        } else {
            int v = px(cur, idx) >> 1;      // 3 字节原值：蓝色最低位本来就没有
            out.write((v >> 16) & 0xFF);
            out.write((v >> 8) & 0xFF);
            out.write(v & 0xFF);
        }
    }

    /** 压缩一行：cur / seed 每像素 0xRRGGBB；返回该行的 Bert 载荷（可能是 0 字节）。 */
    static byte[] encodeRow(int[] rgb, int[] seed) {
        int n = rgb.length;
        if (work.length != n) work = new int[n];
        int[] cur = work;
        System.arraycopy(rgb, 0, cur, 0, n);

        int last = n - 1;
        ByteArrayOutputStream out = new ByteArrayOutputStream(Math.max(1024, n));

        // 行尾哨兵：保证它既不等于左边像素、也不等于种子行的最后一个像素。
        int realLast = px(cur, last);
        int newLast = realLast;
        while ((px(cur, last - 1) == newLast) || (px(seed, last) == newLast)) {
            newLast = (newLast + 0x100) & KWHITE;
            cur[last] = newLast;
        }

        int curPixel = 0;
        int cached = KWHITE;
        boolean done = false;

        do {
            int cmd = 0;
            int replacementCount = 0;
            int source = 0;

            // 先数这一行能直接照抄种子行的像素个数。
            int seedStart = curPixel;
            while (px(seed, curPixel) == px(cur, curPixel)) curPixel++;
            int seedCopy = curPixel - seedStart;

            if (curPixel == last) {                     // 走到最后一个像素
                cur[last] = realLast;
                if (px(seed, curPixel) == realLast) {
                    done = true;                        // 和种子行一样，收工
                } else {
                    cmd = 0;
                    source = 0;
                    replacementCount = 1;
                    curPixel++;
                }
            } else {
                int rc = curPixel;
                int rle = px(cur, curPixel);
                curPixel++;
                while (rle == px(cur, curPixel)) curPixel++;
                curPixel--;
                replacementCount = curPixel - rc;
                if (replacementCount > 0) {             // 同色连续 >= 2 → RLE
                    curPixel++;
                    replacementCount++;
                    if (cached == rle) {
                        source = 0x60;                  // 用缓存色
                    } else if (px(seed, curPixel - replacementCount + 1) == rle) {
                        source = 0x40;                  // 取种子行右上
                    } else if ((curPixel - replacementCount > 0)
                            && (px(cur, curPixel - replacementCount - 1) == rle)) {
                        source = 0x20;                  // 取左边
                    } else {
                        source = 0x00;
                        cached = rle;
                    }
                    cmd = 0x80;
                }
                if (curPixel == last) {
                    if (realLast == rle) {
                        cur[last] = realLast;
                        replacementCount++;
                        curPixel++;
                    }
                }
                if (replacementCount == 0) {            // 原样像素（字面量）
                    int temp = px(cur, curPixel);
                    cmd = 0;
                    if (cached == temp) {
                        source = 0x60;
                    } else if (px(seed, curPixel + 1) == temp) {
                        source = 0x40;
                    } else if (curPixel > 0 && (px(cur, curPixel - 1) == temp)) {
                        source = 0x20;
                    } else {
                        source = 0x00;
                        cached = temp;
                    }
                    int litStart = curPixel;
                    int nextPix = px(cur, curPixel + 1);
                    while (true) {
                        curPixel++;
                        if (curPixel == last) {
                            cur[last] = realLast;
                            curPixel++;
                            break;
                        }
                        int cachePixel = nextPix;
                        nextPix = px(cur, curPixel + 1);
                        if (!((cachePixel != nextPix) && (cachePixel != px(seed, curPixel)))) break;
                    }
                    replacementCount = curPixel - litStart;
                }
            }

            if (!done) {
                if (cmd == 0) {
                    replacementCount -= 1;
                    out.write(cmd | source | (Math.min(3, seedCopy) << 3) | Math.min(7, replacementCount));
                    if (seedCopy >= 3) vli(out, seedCopy - 3);
                    replacementCount += 1;
                    int total = replacementCount;
                    int up = 1;
                    if (source != 0) {                  // 第一个像素来自别处，不另发
                        replacementCount -= 1;
                        up = 2;
                    }
                    for (; up <= total; up++) {
                        emitPixel(out, cur, seed, curPixel - replacementCount);
                        if (((up - 8) % 255) == 0) {    // 长字面量每 255 个像素补一个长度字节
                            out.write(Math.min(255, total - up));
                        }
                        replacementCount--;
                    }
                } else {
                    replacementCount -= 2;
                    out.write(cmd | source | (Math.min(3, seedCopy) << 3) | Math.min(7, replacementCount));
                    if (seedCopy >= 3) vli(out, seedCopy - 3);
                    replacementCount += 2;
                    if (source == 0x00) {
                        emitPixel(out, cur, seed, curPixel - replacementCount);
                    }
                    if (replacementCount - 2 >= 7) vli(out, replacementCount - (7 + 2));
                }
            }
        } while (curPixel <= last && !done);

        return out.toByteArray();
    }
}
