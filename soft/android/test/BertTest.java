package com.xbprint.bridge;

import java.io.*;
import java.util.*;

public class BertTest {
    public static void main(String[] args) throws Exception {
        DataInputStream in = new DataInputStream(new BufferedInputStream(new FileInputStream(args[0])));
        StringBuilder sb = new StringBuilder();
        int rows = in.readInt();
        int w = in.readInt();
        int[] seed = new int[w];
        Arrays.fill(seed, 0xFFFFFF);
        for (int y = 0; y < rows; y++) {
            int[] row = new int[w];
            for (int x = 0; x < w; x++) row[x] = in.readInt();
            byte[] enc = Bert.encodeRow(row, seed);
            sb.append(y).append(' ');
            for (byte b : enc) sb.append(String.format("%02x", b));
            sb.append('\n');
            seed = row;
        }
        System.out.print(sb);
    }
}
