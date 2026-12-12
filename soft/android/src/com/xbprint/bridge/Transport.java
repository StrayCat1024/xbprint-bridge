package com.xbprint.bridge;

import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.IOException;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.util.zip.CRC32;

/**
 * 发送层抽象。固件现在是裸流（9100 收到什么就写什么），帧模式等固件支持后直接切换。
 *
 * 帧格式（小端）：
 *   MAGIC 4B "PRBX"（即 0x50 0x52 0x42 0x58）  VER 1B  TYPE 1B  FLAGS 2B
 *   SEQ 4B  LEN 4B  CRC32 4B（对负载）
 * 负载：
 *   JOB_BEGIN: JSON {name, total_bytes, page_count, sha256, resume_from}
 *   JOB_DATA : 原始作业字节
 *   JOB_END  : 空
 *   ACK      : 4B 已确认的累计字节数
 */
interface JobTransport {
    void send(byte[] job, String name, Board.Progress cb) throws Exception;
}

final class RawTransport implements JobTransport {
    private final String host;
    private final int port;

    RawTransport(String host, int port) {
        this.host = host;
        this.port = port;
    }

    public void send(byte[] job, String name, Board.Progress cb) throws Exception {
        Board.send(host, job, 5000, cb);
    }
}

final class FrameTransport implements JobTransport {

    static final int TYPE_BEGIN = 1, TYPE_DATA = 2, TYPE_END = 3, TYPE_ABORT = 4,
            TYPE_STATUS_REQ = 5, TYPE_STATUS_RESP = 6, TYPE_ACK = 7;
    static final int WINDOW = 64 * 1024;

    private final String host;
    private final int port;

    FrameTransport(String host, int port) {
        this.host = host;
        this.port = port;
    }

    private static byte[] frame(int type, int seq, byte[] payload) {
        CRC32 crc = new CRC32();
        crc.update(payload == null ? new byte[0] : payload);
        ByteArrayOutputStream o = new ByteArrayOutputStream(16 + (payload == null ? 0 : payload.length));
        o.write('P'); o.write('R'); o.write('B'); o.write('X');
        o.write(1);
        o.write(type);
        o.write(0); o.write(0);
        writeLE32(o, seq);
        writeLE32(o, payload == null ? 0 : payload.length);
        writeLE32(o, (int) crc.getValue());
        if (payload != null && payload.length > 0) o.write(payload, 0, payload.length);
        return o.toByteArray();
    }

    public void send(byte[] job, String name, Board.Progress cb) throws Exception {
        Socket s = new Socket();
        try {
            s.connect(new InetSocketAddress(host, port), 5000);
            s.setSoTimeout(2000);
            s.setTcpNoDelay(true);
            OutputStream os = s.getOutputStream();
            DataInputStream in = new DataInputStream(s.getInputStream());

            String begin = "{\"name\":\"" + name + "\",\"total_bytes\":" + job.length
                    + ",\"page_count\":1,\"sha256\":\"\",\"resume_from\":0}";
            os.write(frame(TYPE_BEGIN, 1, begin.getBytes("UTF-8")));
            os.flush();

            int seq = 2;
            int sent = 0;
            while (sent < job.length) {
                int n = Math.min(WINDOW, job.length - sent);
                byte[] part = new byte[n];
                System.arraycopy(job, sent, part, 0, n);
                os.write(frame(TYPE_DATA, seq++, part));
                os.flush();
                sent += n;
                if (cb != null) cb.onProgress(sent, job.length);
                waitAck(in, sent);
            }
            os.write(frame(TYPE_END, seq, new byte[0]));
            os.flush();
            waitAck(in, job.length);
        } finally {
            try { s.close(); } catch (Exception ignored) { }
        }
    }

    /** 帧模式需要固件回 ACK；没有回应就抛异常（调用方会回退到裸流）。 */
    private static void waitAck(DataInputStream in, int expect) throws IOException {
        byte[] head = new byte[16];
        in.readFully(head);
        if (head[0] != 'P' || head[1] != 'R' || head[2] != 'B' || head[3] != 'X') {
            throw new IOException("帧头不对（固件还不支持帧模式）");
        }
        int type = head[5] & 0xFF;
        int len = readLE32(head, 12);
        byte[] payload = new byte[Math.max(0, len)];
        if (len > 0) in.readFully(payload);
        if (type != TYPE_ACK) throw new IOException("期望 ACK，收到 type=" + type);
        int acked = payload.length >= 4 ? readLE32(payload, 0) : 0;
        if (acked < expect) throw new IOException("ACK 落后: " + acked + " < " + expect);
    }

    private static int readLE32(byte[] b, int off) {
        return (b[off] & 0xFF) | ((b[off + 1] & 0xFF) << 8) | ((b[off + 2] & 0xFF) << 16) | ((b[off + 3] & 0xFF) << 24);
    }

    private static void writeLE32(ByteArrayOutputStream o, int v) {
        o.write(v & 0xFF);
        o.write((v >> 8) & 0xFF);
        o.write((v >> 16) & 0xFF);
        o.write((v >> 24) & 0xFF);
    }
}
