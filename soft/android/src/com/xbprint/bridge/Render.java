package com.xbprint.bridge;

import android.content.ContentResolver;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Rect;
import android.graphics.Typeface;
import android.graphics.pdf.PdfRenderer;
import android.net.Uri;
import android.os.ParcelFileDescriptor;

import java.io.InputStream;
import java.util.ArrayList;
import java.util.List;

/** 把文字 / 图片 / PDF 渲染成 1-bit 行（1 = 有墨），宽高按 600dpi A4。 */
final class Render {

    static final int W = Pcl.A4_W;
    static final int H = Pcl.A4_H;
    static final int STRIDE = (W + 7) / 8;

    private Render() {}

    // ------------------------------------------------------------- 文字
    /** 单页（兼容旧调用）。 */
    static byte[][] text(String text, float fontPt, float marginMm) {
        List<byte[][]> pages = textPages(text, fontPt, marginMm);
        return pages.isEmpty() ? new byte[H][0] : pages.get(0);
    }

    /** 长文本自动分页：按行高算出每页能放几行，再一页一页画。 */
    static List<byte[][]> textPages(String text, float fontPt, float marginMm) {
        float px = fontPt / 72f * 600f;
        Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        paint.setTextSize(px);
        paint.setTypeface(Typeface.create("sans-serif", Typeface.NORMAL));
        paint.setColor(0xFF000000);

        int margin = (int) (marginMm / 25.4f * 600);
        int maxW = W - 2 * margin;
        List<String> lines = wrap(text, paint, maxW);
        int lineH = Math.max(8, (int) (px * 1.5f));
        int perPage = Math.max(1, (H - 2 * margin) / lineH);

        int total = Math.max(1, (lines.size() + perPage - 1) / perPage);
        total = Math.min(total, 30);                       // 上限 30 页

        List<byte[][]> out = new ArrayList<byte[][]>();
        for (int p = 0; p < total; p++) {
            byte[][] rows = new byte[H][];
            int y = margin;
            for (int k = p * perPage; k < Math.min(lines.size(), (p + 1) * perPage); k++) {
                drawTextLine(rows, lines.get(k), paint, margin, y, lineH);
                y += lineH;
            }
            for (int i = 0; i < H; i++) if (rows[i] == null) rows[i] = new byte[STRIDE];
            out.add(rows);
        }
        return out;
    }

    private static void drawTextLine(byte[][] rows, String line, Paint paint,
                                     int x, int y, int lineH) {
        Bitmap strip = Bitmap.createBitmap(W, lineH, Bitmap.Config.ARGB_8888);
        Canvas c = new Canvas(strip);
        c.drawColor(0xFFFFFFFF);
        Paint.FontMetrics fm = paint.getFontMetrics();
        float baseline = -fm.ascent + (lineH - (fm.descent - fm.ascent)) / 2f;
        c.drawText(line, x, baseline, paint);
        blit(strip, rows, 0, y, W, STRIDE);
        strip.recycle();
    }

    private static List<String> wrap(String text, Paint paint, int maxW) {
        List<String> out = new ArrayList<String>();
        String[] paras = text.replace("\r\n", "\n").replace('\r', '\n').split("\n", -1);
        for (String para : paras) {
            if (para.length() == 0) { out.add(""); continue; }
            StringBuilder cur = new StringBuilder();
            int lastSpace = -1;
            for (int i = 0; i < para.length(); i++) {
                char ch = para.charAt(i);
                cur.append(ch);
                if (paint.measureText(cur.toString()) > maxW && cur.length() > 1) {
                    int cut = -1;
                    if (lastSpace > 0) cut = lastSpace;
                    if (cut > 0) {
                        out.add(cur.substring(0, cut));
                        String rest = cur.substring(cut + 1);
                        cur.setLength(0);
                        cur.append(rest);
                    } else {
                        cur.setLength(cur.length() - 1);
                        out.add(cur.toString());
                        cur.setLength(0);
                        cur.append(ch);
                    }
                    lastSpace = -1;
                }
                if (ch == ' ') lastSpace = cur.length() - 1;
            }
            if (cur.length() > 0) out.add(cur.toString());
        }
        return out;
    }

    // ------------------------------------------------------------- 图片
    /** 图片是不是横的（宽 > 高）——决定这一页要不要转 90° 画。 */
    static boolean landscapeOf(ContentResolver cr, Uri uri) throws Exception {
        BitmapFactory.Options o = new BitmapFactory.Options();
        o.inJustDecodeBounds = true;
        try (InputStream in = cr.openInputStream(uri)) {
            BitmapFactory.decodeStream(in, null, o);
        }
        return o.outWidth > 0 && o.outHeight > 0 && o.outWidth > o.outHeight;
    }

    /**
     * 一页的几何关系。
     *
     * 打印机只认竖着的光栅，而且可打印宽度实测只有 2300 点（300dpi = 195mm），
     * 光栅再宽右边会被硬切掉。所以「横版」只能在应用里把内容转 90° 画进竖光栅：
     *   portrait ：光栅 = 内容 = 2410 × 3508
     *   landscape：内容 = 3508 × 2300（297×195mm），光栅 = 2300 × 3508
     */
    static final class Geom {
        final int rasterW, rasterH, pageW, pageH, dpi;
        final boolean land;
        Geom(boolean land, int dpi) {
            this.land = land;
            this.dpi = dpi;
            boolean mono = dpi == 600;
            int pw = mono ? Pcl.A4_W : Pcl.A4_300_W;          // 竖版光栅宽
            int ph = mono ? Pcl.A4_H : Pcl.A4_300_H;          // 竖版光栅高
            int shortSide = mono ? PRINT_W_600 : PRINT_W_300; // 实测可打印宽度
            rasterW = land ? shortSide : pw;
            rasterH = ph;
            pageW = land ? ph : rasterW;
            pageH = land ? shortSide : ph;
        }
    }

    /** 实测可打印宽度：300dpi 2300 点（195mm），600dpi 翻倍。 */
    static final int PRINT_W_300 = 2300;
    static final int PRINT_W_600 = 4600;

    /** 分带渲染的回调：一条带画好就交出去，整页位图不用常驻内存。 */
    interface BandSink {
        void band(int y0, int bh, Bitmap b) throws Exception;
    }

    /** 按版心把图片画到光栅上；land 时整体转 90°（纸不动，内容转）。 */
    private static void renderBands(Bitmap src, float marginMm, boolean fill, Geom g, BandSink sink)
            throws Exception {
        int margin = Math.round(marginMm / 25.4f * g.dpi);
        int maxW = g.pageW - 2 * margin, maxH = g.pageH - 2 * margin;
        float scale = fill
                ? Math.max((float) maxW / src.getWidth(), (float) maxH / src.getHeight())
                : Math.min((float) maxW / src.getWidth(), (float) maxH / src.getHeight());
        int nw = Math.max(1, Math.round(src.getWidth() * scale));
        int nh = Math.max(1, Math.round(src.getHeight() * scale));
        int px = (g.pageW - nw) / 2, py = (g.pageH - nh) / 2;
        Rect dst = new Rect(px, py, px + nw, py + nh);
        Paint paint = new Paint(Paint.FILTER_BITMAP_FLAG | Paint.ANTI_ALIAS_FLAG);

        final int bandRows = 128;
        Bitmap band = Bitmap.createBitmap(g.rasterW, Math.min(bandRows, g.rasterH),
                Bitmap.Config.ARGB_8888);
        Canvas c = new Canvas(band);
        for (int y0 = 0; y0 < g.rasterH; y0 += bandRows) {
            int bh = Math.min(bandRows, g.rasterH - y0);
            band.eraseColor(Color.WHITE);
            c.save();
            c.translate(0, -y0);
            if (g.land) {                       // 内容坐标 (u,v) → 光栅 (rasterW-1-v, u)
                c.translate(g.rasterW - 1, 0);
                c.rotate(90);
            }
            if (fill) c.clipRect(margin, margin, g.pageW - margin, g.pageH - margin);
            c.drawBitmap(src, null, dst, paint);
            c.restore();
            sink.band(y0, bh, band);
        }
        band.recycle();
    }

    static byte[][] image(ContentResolver cr, Uri uri, float marginMm) throws Exception {
        return image(cr, uri, marginMm, false);
    }

    static byte[][] image(ContentResolver cr, Uri uri, float marginMm, boolean fill) throws Exception {
        Mono m = imagePage(cr, uri, marginMm, fill);
        return m.rows;
    }

    /** 1bit 页 + 它用的光栅宽度（横版页的光栅比 A4_W 窄）。 */
    static final class Mono {
        byte[][] rows;
        int width;
        boolean land;
    }

    /** 图片 → 1bit 页，按图片宽高自动选横竖。 */
    static Mono imagePage(ContentResolver cr, Uri uri, float marginMm, boolean fill) throws Exception {
        boolean land = landscapeOf(cr, uri);
        Geom g = new Geom(land, 600);
        Bitmap src = decodeImage(cr, uri, g.pageW);
        final int stride = (g.rasterW + 7) / 8;
        final byte[][] rows = new byte[g.rasterH][];
        for (int i = 0; i < g.rasterH; i++) rows[i] = new byte[stride];
        try {
            renderBands(src, marginMm, fill, g, thresholdSink(rows, g.rasterW));
        } finally {
            src.recycle();
        }
        Mono m = new Mono();
        m.land = land;
        m.width = g.rasterW;
        m.rows = rows;
        return m;
    }

    /** 把每条带按亮度阈值转成 1bit 写进 rows（透明当白）。 */
    private static BandSink thresholdSink(final byte[][] rows, final int w) {
        return new BandSink() {
            final int[] line = new int[w];
            public void band(int y0, int bh, Bitmap b) {
                for (int r = 0; r < bh; r++) {
                    b.getPixels(line, 0, w, 0, r, w, 1);
                    byte[] dst = rows[y0 + r];
                    for (int x = 0; x < w; x++) {
                        int px = line[x];
                        if ((px >>> 24) < 64) continue;
                        int lum = (((px >> 16) & 0xFF) * 30 + ((px >> 8) & 0xFF) * 59
                                + (px & 0xFF) * 11) / 100;
                        if (lum < 150) dst[x >> 3] |= (0x80 >> (x & 7));
                    }
                }
            }
        };
    }

    /** 按目标页面宽度解码（限制采样率，省内存）。 */
    private static Bitmap decodeImage(ContentResolver cr, Uri uri, int targetW) throws Exception {
        BitmapFactory.Options o = new BitmapFactory.Options();
        o.inJustDecodeBounds = true;
        try (InputStream in = cr.openInputStream(uri)) {
            BitmapFactory.decodeStream(in, null, o);
        }
        if (o.outWidth <= 0) throw new Exception("图片解码失败");
        int sample = 1;
        while (o.outWidth / (sample * 2) >= targetW) sample *= 2;
        BitmapFactory.Options o2 = new BitmapFactory.Options();
        o2.inSampleSize = sample;
        o2.inPreferredConfig = Bitmap.Config.ARGB_8888;
        Bitmap src;
        try (InputStream in = cr.openInputStream(uri)) {
            src = BitmapFactory.decodeStream(in, null, o2);
        }
        if (src == null) throw new Exception("图片解码失败");
        return src;
    }

    /** 彩色页：300dpi RGB，打印机自己做半色调。返回页面字节 + 预览图。 */
    static final class ColorJob {
        byte[] page;
        Bitmap preview;
        boolean land;
    }

    /** 图片 → 彩色页（分带渲染，内存只占一条带；宽的图自动转 90°）。 */
    static ColorJob colorPage(ContentResolver cr, Uri uri, float marginMm, boolean fill) throws Exception {
        boolean land = landscapeOf(cr, uri);
        Geom g = new Geom(land, Pcl.CDPI);
        Bitmap src = decodeImage(cr, uri, g.pageW);
        try {
            return colorPageFromBitmap(src, marginMm, fill, land);
        } finally {
            src.recycle();
        }
    }

    /** 已经解好的位图 → 彩色页（竖版）。 */
    static ColorJob colorPageFromBitmap(Bitmap src, float marginMm, boolean fill) throws Exception {
        return colorPageFromBitmap(src, marginMm, fill, false);
    }

    /** land=true：内容画成横版（297×195mm），再整体转 90° 进竖光栅。 */
    static ColorJob colorPageFromBitmap(Bitmap src, float marginMm, boolean fill, final boolean land)
            throws Exception {
        final Geom g = new Geom(land, Pcl.CDPI);
        final Pcl.ColorPage page = new Pcl.ColorPage(g.rasterW, Pcl.CDPI);
        final int[] line = new int[g.rasterW];
        renderBands(src, marginMm, fill, g, new BandSink() {
            public void band(int y0, int bh, Bitmap b) {
                for (int r = 0; r < bh; r++) {
                    b.getPixels(line, 0, g.rasterW, 0, r, g.rasterW, 1);
                    page.row(line);
                }
            }
        });
        ColorJob job = new ColorJob();
        job.land = land;
        job.page = page.finish();
        job.preview = colorPreview(src, marginMm, fill, land);
        android.util.Log.i("xbcolor", "src=" + src.getWidth() + "x" + src.getHeight()
                + " land=" + land + " raster=" + g.rasterW + "x" + g.rasterH
                + " rows=" + page.rows() + " bytes=" + job.page.length);
        return job;
    }

    /** 彩色页的小预览图（同一套版心规则，整页都画出来）。 */
    static Bitmap colorPreview(Bitmap src, float marginMm, boolean fill) {
        return colorPreview(src, marginMm, fill, false);
    }

    static Bitmap colorPreview(Bitmap src, float marginMm, boolean fill, boolean land) {
        Geom g = new Geom(land, Pcl.CDPI);
        final int cw = g.pageW, ch = g.pageH;
        final int pw = 560;
        float k = (float) pw / cw;
        int ph = Math.round(ch * k);
        int margin = Math.round(marginMm / 25.4f * g.dpi * k);
        int maxW = pw - 2 * margin, maxH = ph - 2 * margin;
        float scale = fill
                ? Math.max((float) maxW / src.getWidth(), (float) maxH / src.getHeight())
                : Math.min((float) maxW / src.getWidth(), (float) maxH / src.getHeight());
        int nw = Math.max(1, Math.round(src.getWidth() * scale));
        int nh = Math.max(1, Math.round(src.getHeight() * scale));
        Bitmap out = Bitmap.createBitmap(pw, ph, Bitmap.Config.ARGB_8888);
        Canvas c = new Canvas(out);
        c.drawColor(Color.WHITE);
        c.save();
        if (fill) c.clipRect(margin, margin, pw - margin, ph - margin);
        c.drawBitmap(src, null, new Rect((pw - nw) / 2, (ph - nh) / 2,
                (pw - nw) / 2 + nw, (ph - nh) / 2 + nh), new Paint(Paint.FILTER_BITMAP_FLAG));
        c.restore();
        return out;
    }

    /**
     * 横版测试页：外框 + 标尺 + 四边文字。
     * 打出来如果字在左上、四边框线都在，就说明横版方向对、也没被裁掉。
     */
    static Bitmap landscapeTestBitmap() {
        final int cw = Pcl.A4L_300_W, ch = Pcl.A4L_300_H;
        Bitmap bmp = Bitmap.createBitmap(cw, ch, Bitmap.Config.ARGB_8888);
        Canvas c = new Canvas(bmp);
        c.drawColor(Color.WHITE);
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        p.setColor(Color.BLACK);

        int inset = Math.round(12 / 25.4f * Pcl.CDPI);      // 离纸边 12mm 的外框

        p.setStyle(Paint.Style.STROKE);
        p.setStrokeWidth(5);
        c.drawRect(inset, inset, cw - inset, ch - inset, p);
        p.setStyle(Paint.Style.FILL);

        // 顶部标尺：每 100 点一格，每 500 点标数字
        p.setStrokeWidth(2);
        p.setTextSize(30);
        for (int k = 0; inset + k * 100 <= cw - inset; k++) {
            int x = inset + k * 100;
            int hgt = (k % 5 == 0) ? 40 : 18;
            c.drawLine(x, inset, x, inset + hgt, p);
            if (k % 5 == 0) c.drawText(String.valueOf(k * 100), x + 5, inset + 40 + 32, p);
        }

        p.setTextSize(96);
        c.drawText("横版 LANDSCAPE", inset + 60, inset + 160, p);
        p.setTextSize(38);
        c.drawText("字在这一头的左上角 = 方向对；右边和下边的框线也都在 = 没被裁。",
                inset + 60, inset + 240, p);

        p.setTextSize(52);
        c.drawText("上 TOP", cw / 2 - 90, inset + 40 + 32, p);
        c.drawText("下 BOTTOM", cw / 2 - 170, ch - inset - 30, p);
        c.save();
        c.rotate(-90, inset + 60, ch / 2);
        c.drawText("左 LEFT", inset + 60 - 110, ch / 2, p);
        c.restore();
        c.save();
        c.rotate(90, cw - inset - 60, ch / 2);
        c.drawText("右 RIGHT", cw - inset - 60 - 110, ch / 2, p);
        c.restore();

        // 四角实心小块，方便对齐看裁切
        p.setStrokeWidth(1);
        int s = 40;
        c.drawRect(inset, inset, inset + s, inset + s, p);
        c.drawRect(cw - inset - s, inset, cw - inset, inset + s, p);
        c.drawRect(inset, ch - inset - s, inset + s, ch - inset, p);
        c.drawRect(cw - inset - s, ch - inset - s, cw - inset, ch - inset, p);
        return bmp;
    }

    /** 彩色测试页：8 个色块 + 标注，用来确认打印机的彩色通道。 */
    static Bitmap colorTestBitmap() {
        final int cw = Pcl.A4_300_W;
        int h = 2000;
        Bitmap bmp = Bitmap.createBitmap(cw, h, Bitmap.Config.ARGB_8888);
        Canvas c = new Canvas(bmp);
        c.drawColor(Color.WHITE);
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        p.setTextSize(46);
        p.setColor(Color.BLACK);
        c.drawText("XB COLOR TEST 300dpi", 80, 90, p);
        int[] colors = {0xFFFF0000, 0xFF00A000, 0xFF0000FF, 0xFF000000,
                0xFFFFFF00, 0xFF00FFFF, 0xFFFF00FF, 0xFFFFFFFF};
        String[] names = {"RED", "GREEN", "BLUE", "BLACK", "YELLOW", "CYAN", "MAGENTA", "WHITE"};
        int bw = (cw - 160) / 4, bh = 560;
        for (int i = 0; i < colors.length; i++) {
            int x = 80 + (i % 4) * bw;
            int y = 140 + (i / 4) * (bh + 120);
            Paint fp = new Paint();
            fp.setColor(colors[i]);
            c.drawRect(x, y, x + bw - 40, y + bh, fp);
            if (i == 7) {
                Paint edge = new Paint();
                edge.setStyle(Paint.Style.STROKE);
                edge.setStrokeWidth(3);
                edge.setColor(Color.BLACK);
                c.drawRect(x, y, x + bw - 40, y + bh, edge);
            }
            c.drawText(names[i], x + 10, y + bh + 60, p);
        }
        return bmp;
    }

    // ---------------------------------------------------------- 色彩诊断
    /**
     * 色彩诊断页：21 级灰阶、同一张照片的 100% 与 60% 墨量、三条渐变、8 个纯色块、
     * 一块平滑的大面积渐变。用来看打印机把 8bit RGB 变成墨点时到底偏色、断层还是墨水过量。
     */
    static Bitmap diagBitmap(android.content.res.AssetManager am) throws Exception {
        final int cw = Pcl.A4_300_W, ch = Pcl.A4_300_H;
        Bitmap bmp = Bitmap.createBitmap(cw, ch, Bitmap.Config.ARGB_8888);
        Canvas c = new Canvas(bmp);
        c.drawColor(Color.WHITE);
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        Paint text = new Paint(Paint.ANTI_ALIAS_FLAG);
        text.setTextSize(30);
        text.setColor(Color.BLACK);

        // ① 21 级灰阶
        int n = 21, gx = 100, gy = 140, gw = (cw - 200) / n, gh = 130;
        for (int i = 0; i < n; i++) {
            int v = Math.round(255f * i / (n - 1));
            p.setColor(0xFF000000 | (v << 16) | (v << 8) | v);
            c.drawRect(gx + i * gw, gy, gx + i * gw + gw - 2, gy + gh, p);
        }
        c.drawText("A 灰阶 0 → 255（看有没有偏色/断层）", gx, gy - 18, text);

        // ② 同一张照片：原样 vs 60% 墨量
        Bitmap src = BitmapFactory.decodeStream(am.open("diag_cat.jpg"));
        if (src != null) {
            int w = 620, h = Math.round(src.getHeight() * (float) w / src.getWidth());
            int top = 320;
            c.drawBitmap(src, null, new Rect(120, top, 120 + w, top + h), p);
            c.drawText("B 原样", 120, top - 14, text);

            Bitmap low = Bitmap.createBitmap(src.getWidth(), src.getHeight(), Bitmap.Config.ARGB_8888);
            Canvas lc = new Canvas(low);
            lc.drawColor(Color.WHITE);
            android.graphics.ColorMatrix cm = new android.graphics.ColorMatrix(new float[]{
                    0.6f, 0, 0, 0, 102,
                    0, 0.6f, 0, 0, 102,
                    0, 0, 0.6f, 0, 102,
                    0, 0, 0, 1, 0});
            Paint lp = new Paint(Paint.FILTER_BITMAP_FLAG);
            lp.setColorFilter(new android.graphics.ColorMatrixColorFilter(cm));
            lc.drawBitmap(src, 0, 0, lp);
            c.drawBitmap(low, null, new Rect(120 + w + 160, top, 120 + w + 160 + w, top + h), p);
            c.drawText("C 60% 墨量", 120 + w + 160, top - 14, text);
            low.recycle();
            src.recycle();
        }

        // ③ 三条平滑渐变 1300 → 1450
        int by = 1300, bh = 34, bx0 = 100, bx1 = cw - 100;
        int[][] pairs = {{0xFFFF0000, 0xFF00FF00}, {0xFF00FF00, 0xFF0000FF}, {0xFF0000FF, 0xFFFF0000}};
        int gw2 = bx1 - bx0;
        for (int k = 0; k < pairs.length; k++) {
            int y = by + k * (bh + 16);
            int[] strip = new int[gw2 * bh];
            int a = pairs[k][0], b2 = pairs[k][1];
            for (int x = 0; x < gw2; x++) {
                float tt = (float) x / (gw2 - 1);
                int r = Math.round(((a >> 16) & 255) + (((b2 >> 16) & 255) - ((a >> 16) & 255)) * tt);
                int g = Math.round(((a >> 8) & 255) + (((b2 >> 8) & 255) - ((a >> 8) & 255)) * tt);
                int bl = Math.round((a & 255) + ((b2 & 255) - (a & 255)) * tt);
                int col = 0xFF000000 | (r << 16) | (g << 8) | bl;
                for (int yy = 0; yy < bh; yy++) strip[yy * gw2 + x] = col;
            }
            c.drawBitmap(Bitmap.createBitmap(strip, gw2, bh, Bitmap.Config.ARGB_8888), null,
                    new Rect(bx0, y, bx1, y + bh), p);
        }
        c.drawText("D 三条渐变（看有没有台阶/断色）", bx0, by - 18, text);

        // ④ 8 个纯色块 1520 → 1700
        int[] colors = {0xFFFF0000, 0xFF00A000, 0xFF0000FF, 0xFF000000,
                0xFFFFFF00, 0xFF00FFFF, 0xFFFF00FF, 0xFFFFFFFF};
        int sw = (cw - 200) / 8, sy = 1520;
        for (int i = 0; i < colors.length; i++) {
            p.setColor(colors[i]);
            c.drawRect(100 + i * sw, sy, 100 + i * sw + sw - 3, sy + 180, p);
        }
        c.drawText("E 纯色块（红 绿 蓝 黑 黄 青 品红 白）", 100, sy - 18, text);

        // ⑤ 一块大面积平滑渐变（照片式连续调，测 delta 通路）
        int ry = 1820, rh = 520, rx0 = 100, rx1 = cw - 100;
        int fw = rx1 - rx0;
        int[] blob = new int[fw * rh];
        for (int y = 0; y < rh; y++) {
            float u = (float) y / rh;
            for (int x = 0; x < fw; x++) {
                float tx = (float) x / fw;
                int r = Math.round(150 + 80 * (float) Math.sin(tx * 3.14 + u * 2));
                int g = Math.round(140 + 70 * (float) Math.sin(tx * 2.2 + u * 3));
                int bl = Math.round(160 + 60 * (float) Math.sin(tx * 1.7 + u * 1.2));
                blob[y * fw + x] = 0xFF000000 | (Math.max(0, Math.min(255, r)) << 16)
                        | (Math.max(0, Math.min(255, g)) << 8) | Math.max(0, Math.min(255, bl));
            }
        }
        c.drawBitmap(Bitmap.createBitmap(blob, fw, rh, Bitmap.Config.ARGB_8888), null,
                new Rect(rx0, ry, rx1, ry + rh), p);
        c.drawText("F 大面积连续渐变（看有没有块状/条纹）", rx0, ry - 18, text);

        return bmp;
    }

    // -------------------------------------------------------------- PDF
    /** PDF 页回调：一页一页交给调用方编码，避免整本 PDF 的位图同时驻留内存。 */
    interface PdfSink {
        void onStatus(String s);
        void onPage(int index, int total, byte[][] rows, int widthDots, boolean land) throws Exception;
    }

    static int pdfPageCount(ContentResolver cr, Uri uri) throws Exception {
        ParcelFileDescriptor fd = cr.openFileDescriptor(uri, "r");
        if (fd == null) throw new Exception("打不开 PDF");
        PdfRenderer renderer = new PdfRenderer(fd);
        try {
            return renderer.getPageCount();
        } finally {
            renderer.close();
            fd.close();
        }
    }

    static void pdfEach(ContentResolver cr, Uri uri, float marginMm, PdfSink sink) throws Exception {
        ParcelFileDescriptor fd = cr.openFileDescriptor(uri, "r");
        if (fd == null) throw new Exception("打不开 PDF");
        PdfRenderer renderer = new PdfRenderer(fd);
        try {
            int count = renderer.getPageCount();
            if (count < 1) throw new Exception("PDF 没有页面");
            int total = Math.min(count, 30);
            for (int i = 0; i < total; i++) {
                sink.onStatus("渲染第 " + (i + 1) + "/" + total + " 页…");
                PdfRenderer.Page page = renderer.openPage(i);
                byte[][] rows;
                boolean land;
                try {
                    land = page.getWidth() > page.getHeight();      // 横的 PDF 页用横版
                    rows = renderPdfPage(page, marginMm, land);
                } finally {
                    page.close();
                }
                sink.onPage(i, total, rows, land ? PRINT_W_600 : Pcl.A4_W, land);
            }
        } finally {
            renderer.close();
            fd.close();
        }
    }

    static byte[][] renderPdfPage(PdfRenderer.Page page, float marginMm) throws Exception {
        return renderPdfPage(page, marginMm, false);
    }

    static byte[][] renderPdfPage(PdfRenderer.Page page, float marginMm, boolean land) throws Exception {
        Geom g = new Geom(land, 600);
        float scale = 2410f / page.getWidth();          // 先按 300dpi 渲染，再 2 倍放大
        int bw = Math.round(page.getWidth() * scale);
        int bh = Math.round(page.getHeight() * scale);
        Bitmap bmp = Bitmap.createBitmap(bw, bh, Bitmap.Config.ARGB_8888);
        bmp.eraseColor(Color.WHITE);
        page.render(bmp, null, null, PdfRenderer.Page.RENDER_MODE_FOR_PRINT);

        final int stride = (g.rasterW + 7) / 8;
        final byte[][] rows = new byte[g.rasterH][];
        for (int i = 0; i < g.rasterH; i++) rows[i] = new byte[stride];
        try {
            renderBands(bmp, marginMm, false, g, thresholdSink(rows, g.rasterW));
        } finally {
            bmp.recycle();
        }
        return rows;
    }

    /** 裁掉四周空白，只留内容（预览时文字才够大）。 */
    static byte[][] cropToContent(byte[][] rows) {
        if (rows == null || rows.length == 0) return rows;
        int top = -1, bottom = -1, left = Integer.MAX_VALUE, right = -1;
        for (int y = 0; y < rows.length; y++) {
            byte[] r = rows[y];
            if (r == null) continue;
            boolean any = false;
            for (int xb = 0; xb < r.length; xb++) {
                if (r[xb] != 0) {
                    any = true;
                    if (xb < left) left = xb;
                    if (xb > right) right = xb;
                }
            }
            if (any) {
                if (top < 0) top = y;
                bottom = y;
            }
        }
        if (top < 0 || left > right) return rows;
        int w = right - left + 1;
        byte[][] out = new byte[bottom - top + 1][w];
        for (int y = top; y <= bottom; y++) {
            byte[] r = rows[y];
            int n = Math.min(w, r.length - left);
            System.arraycopy(r, left, out[y - top], 0, n);
        }
        return out;
    }

    /** 降采样成预览位图（长边不超过 maxW 像素）。 */
    static Bitmap previewBitmap(byte[][] rows, int maxW) {
        if (rows == null || rows.length == 0 || rows[0] == null) return null;
        int wb = rows[0].length;
        int w = wb * 8;
        int step = Math.max(1, (w + maxW - 1) / maxW);
        int pw = Math.max(1, w / step);
        int ph = Math.max(1, rows.length / step);
        Bitmap bmp = Bitmap.createBitmap(pw, ph, Bitmap.Config.ARGB_8888);
        int[] px = new int[pw];
        for (int y = 0; y < ph; y++) {
            byte[] row = rows[Math.min(rows.length - 1, y * step)];
            for (int x = 0; x < pw; x++) {
                int sx = x * step;
                int b = (row[sx >> 3] >> (7 - (sx & 7))) & 1;
                px[x] = b != 0 ? 0xFF1A1A1A : 0xFFFFFFFF;
            }
            bmp.setPixels(px, 0, pw, 0, y, pw, 1);
        }
        return bmp;
    }

    // ------------------------------------------------------------ 测试页
    /** 内置黄金作业（真 HP 驱动输出，已实测能打）。 */
    static byte[] golden(android.content.res.AssetManager assets) throws Exception {
        try (InputStream in = assets.open("driver_page.prn")) {
            java.io.ByteArrayOutputStream out = new java.io.ByteArrayOutputStream(64 * 1024);
            byte[] buf = new byte[8192];
            int n;
            while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
            return out.toByteArray();
        }
    }

    /** 把 Bitmap 的黑色像素写进 rows（1:1，不考虑缩放）。 */
    private static void blit(Bitmap bmp, byte[][] rows, int offX, int offY, int pageW, int stride) {
        int w = bmp.getWidth(), h = bmp.getHeight();
        int[] line = new int[w];
        for (int y = 0; y < h; y++) {
            int dy = offY + y;
            if (dy < 0 || dy >= rows.length) continue;
            bmp.getPixels(line, 0, w, 0, y, w, 1);
            byte[] dst = rows[dy];
            if (dst == null) { dst = new byte[stride]; rows[dy] = dst; }
            for (int x = 0; x < w; x++) {
                int px = line[x];
                int a = (px >>> 24);
                if (a < 64) continue;                       // 透明当白
                int lum = (((px >> 16) & 0xFF) * 30 + ((px >> 8) & 0xFF) * 59 + (px & 0xFF) * 11) / 100;
                if (lum < 150) {
                    int dx = offX + x;
                    if (dx < 0 || dx >= pageW) continue;
                    dst[dx >> 3] |= (0x80 >> (dx & 7));
                }
            }
        }
    }
}