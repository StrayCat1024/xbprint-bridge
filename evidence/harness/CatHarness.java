package com.xbprint.bridge;

import java.io.*;

public final class CatHarness {
    public static void main(String[] a) throws Exception {
        int W = 2410, H = 3508;
        Pcl.ColorPage page = new Pcl.ColorPage(W, Pcl.CDPI);
        byte[] buf = new byte[W * 3];
        try (DataInputStream in = new DataInputStream(new BufferedInputStream(new FileInputStream(a[0])))) {
            for (int y = 0; y < H; y++) {
                in.readFully(buf);
                int[] line = new int[W];
                for (int x = 0; x < W; x++) {
                    line[x] = ((buf[3*x] & 0xFF) << 16) | ((buf[3*x+1] & 0xFF) << 8) | (buf[3*x+2] & 0xFF);
                }
                page.row(line);
            }
        }
        byte[] out = page.finish();
        try (FileOutputStream f = new FileOutputStream(a[1])) { f.write(out); }
        System.out.println("java page bytes=" + out.length + " rows=" + page.rows());
    }
}
