package com.xbprint.bridge;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.GestureDetector;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.ScrollView;
import android.widget.TextView;

import java.util.ArrayList;
import java.util.List;

/**
 * 打印设置页（这一屏只管一次打印）。
 *
 * 布局只有两块：
 *  上：预览（左右滑翻页，下面一排小圆点）
 *  下：这次要用的全部选项——颜色、铺满、份数、要打哪几页——外加一个「打印」
 *
 * 换颜色 / 换铺满会就地重渲染，不用退出去找设置。设置里只有板子地址和诊断。
 */
public class PreviewActivity extends Activity {

    static final String EXTRA_KIND = "kind";
    static final String EXTRA_TEXT = "text";
    static final String EXTRA_URIS = "uris";
    static final String EXTRA_HOST = "host";
    static final String EXTRA_MODE = "mode";
    static final String EXTRA_CRD = "crd";
    static final String EXTRA_FRAME = "frame";

    private static final int REQ_MORE = 21;

    private int kind, mode, crd;
    private String host, text;
    private boolean frame, color, fill, isColor;
    private ArrayList<String> uris = new ArrayList<String>();

    private final Handler ui = new Handler(Looper.getMainLooper());
    private List<byte[]> pages = new ArrayList<byte[]>();
    private List<Bitmap> colorPreviews = new ArrayList<Bitmap>();
    private List<Boolean> pageLand = new ArrayList<Boolean>();
    private byte[] rawJob;
    private int jobNo;
    private int pageIndex;
    private boolean printed;
    private boolean[] skip;

    private int copies = 1;
    private boolean rendering;
    private boolean printing;
    private int renderSeq;

    private ImageView thumb;
    private LinearLayout dots;
    private TextView pageLabel, infoText, statusText, copiesLabel, pagesLabel, printBtnLabel;
    private Button prevBtn, nextBtn, printBtn, backBtn, colorOn, colorOff, fitBtn, fillBtn, minusBtn, plusBtn, pagesBtn, addBtn;
    private LinearLayout colorRow, fillRow, overlay, sheetOptions, pagerRow, pagesOptionRow;
    private ProgressBar bar;
    private ScrollView scrollView;
    private final java.util.HashMap<Integer, Bitmap> thumbCache = new java.util.HashMap<Integer, Bitmap>();

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        Intent i = getIntent();
        kind = i.getIntExtra(EXTRA_KIND, 100);
        text = i.getStringExtra(EXTRA_TEXT);
        host = i.getStringExtra(EXTRA_HOST);
        mode = i.getIntExtra(EXTRA_MODE, 2);
        crd = i.getIntExtra(EXTRA_CRD, 2);
        frame = i.getBooleanExtra(EXTRA_FRAME, false);
        color = getSharedPreferences("xb", MODE_PRIVATE).getBoolean("color_img", true);
        fill = getSharedPreferences("xb", MODE_PRIVATE).getBoolean("fill_img", false);
        ArrayList<String> u = i.getStringArrayListExtra(EXTRA_URIS);
        if (u != null) uris = u;

        jobNo = getSharedPreferences("xb", MODE_PRIVATE).getInt("job_seq", 0) + 1;
        getSharedPreferences("xb", MODE_PRIVATE).edit().putInt("job_seq", jobNo).apply();

        setContentView(buildUi());
        prepare(false);
    }

    // ------------------------------------------------------------------ UI
    private View buildUi() {
        final FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(0xFFF2F3F5);

        LinearLayout page = new LinearLayout(this);
        page.setOrientation(LinearLayout.VERTICAL);

        // ---------------- 顶栏
        LinearLayout head = Ui.row(this);
        head.setGravity(Gravity.CENTER_VERTICAL);
        head.setPadding(Ui.dp(this, 10), Ui.dp(this, 14), Ui.dp(this, 16), Ui.dp(this, 6));
        backBtn = Ui.ghost(this, "‹ 返回");
        head.addView(backBtn, new LinearLayout.LayoutParams(Ui.dp(this, 86), Ui.dp(this, 42)));
        TextView title = Ui.title(this, "打印设置", 21);
        title.setPadding(Ui.dp(this, 12), 0, 0, 0);
        head.addView(title, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        page.addView(head);

        // ---------------- 预览
        ScrollView scroll = new ScrollView(this);
        scrollView = scroll;
        LinearLayout content = new LinearLayout(this);
        content.setOrientation(LinearLayout.VERTICAL);
        content.setPadding(Ui.dp(this, 16), Ui.dp(this, 4), Ui.dp(this, 16), Ui.dp(this, 12));
        scroll.addView(content);

        LinearLayout card = Ui.card(this);
        card.setPadding(Ui.dp(this, 10), Ui.dp(this, 10), Ui.dp(this, 10), Ui.dp(this, 10));
        thumb = new ImageView(this);
        thumb.setAdjustViewBounds(true);
        thumb.setScaleType(ImageView.ScaleType.FIT_CENTER);
        thumb.setBackgroundColor(Color.WHITE);
        card.addView(thumb, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, Ui.dp(this, 330)));

        dots = new LinearLayout(this);
        dots.setOrientation(LinearLayout.HORIZONTAL);
        dots.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams dp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        dp.topMargin = Ui.dp(this, 8);
        card.addView(dots, dp);

        LinearLayout pager = Ui.row(this);
        pagerRow = pager;
        pager.setGravity(Gravity.CENTER_VERTICAL);
        prevBtn = Ui.ghost(this, "‹");
        nextBtn = Ui.ghost(this, "›");
        pageLabel = Ui.body(this, "第 1 / 1 页");
        pageLabel.setGravity(Gravity.CENTER);
        pager.addView(prevBtn, new LinearLayout.LayoutParams(Ui.dp(this, 56), Ui.dp(this, 40)));
        pager.addView(pageLabel, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        pager.addView(nextBtn, new LinearLayout.LayoutParams(Ui.dp(this, 56), Ui.dp(this, 40)));
        LinearLayout.LayoutParams pp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        pp.topMargin = Ui.dp(this, 6);
        card.addView(pager, pp);

        content.addView(card);
        content.addView(Ui.spacer(this, 10));

        // 详细信息不再占版面（编号/幅面/大小这些，调试时才需要）
        infoText = Ui.mono(this, "");

        page.addView(scroll, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));

        // ---------------- 底部：选项 + 打印
        LinearLayout sheet = new LinearLayout(this);
        sheet.setOrientation(LinearLayout.VERTICAL);
        sheet.setBackgroundColor(Color.WHITE);
        sheet.setPadding(Ui.dp(this, 16), Ui.dp(this, 10), Ui.dp(this, 16), Ui.dp(this, 14));

        sheetOptions = new LinearLayout(this);
        sheetOptions.setOrientation(LinearLayout.VERTICAL);

        colorRow = optionRow("颜色", buildColorSeg());
        fillRow = optionRow("铺满", buildFillSeg());
        sheetOptions.addView(colorRow);
        sheetOptions.addView(fillRow);
        sheetOptions.addView(buildCopiesRow());
        sheetOptions.addView(buildPagesRow());
        sheetOptions.addView(buildAddRow());
        sheet.addView(sheetOptions);

        printBtn = Ui.primary(this, "打印");
        LinearLayout.LayoutParams pb = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        pb.topMargin = Ui.dp(this, 12);
        sheet.addView(printBtn, pb);

        bar = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        bar.setMax(1000);
        LinearLayout.LayoutParams bp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, Ui.dp(this, 5));
        bp.topMargin = Ui.dp(this, 10);
        sheet.addView(bar, bp);

        statusText = Ui.body(this, "");
        statusText.setPadding(0, Ui.dp(this, 6), 0, 0);
        sheet.addView(statusText);

        page.addView(sheet, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        root.addView(page, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));

        // ---------------- 全部页（整屏盖上来，不是往下面塞一块）
        overlay = buildOverlay();
        overlay.setVisibility(View.GONE);
        root.addView(overlay, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));

        // ---------------- 事件
        backBtn.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { finish(); }
        });
        prevBtn.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { showPage(pageIndex - 1); }
        });
        nextBtn.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { showPage(pageIndex + 1); }
        });
        printBtn.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { doPrint(); }
        });
        final GestureDetector gd = new GestureDetector(this, new GestureDetector.SimpleOnGestureListener() {
            @Override
            public boolean onFling(MotionEvent e1, MotionEvent e2, float vx, float vy) {
                if (e1 == null || e2 == null) return false;
                float dx = e2.getX() - e1.getX();
                if (Math.abs(dx) < Ui.dp(PreviewActivity.this, 50)) return false;
                if (dx < 0) showPage(pageIndex + 1); else showPage(pageIndex - 1);
                return true;
            }
        });
        thumb.setOnTouchListener(new View.OnTouchListener() {
            public boolean onTouch(View v, MotionEvent e) {
                gd.onTouchEvent(e);
                return true;
            }
        });

        applyKindUi();
        return root;
    }

    /** 只有图片才有颜色和铺满；文字/PDF/测试页不显示这两行。 */
    private void applyKindUi() {
        int vis = kind == 101 ? View.VISIBLE : View.GONE;
        colorRow.setVisibility(vis);
        fillRow.setVisibility(vis);
        if (kind != 101) {
            color = false;
            fill = false;
        }
        styleSeg(colorOn, color);
        styleSeg(fitBtn, false);
        styleFillSeg();
        setCopies(copies);
        updatePrintLabel();
    }

    private LinearLayout optionRow(String label, View control) {
        LinearLayout r = Ui.row(this);
        r.setGravity(Gravity.CENTER_VERTICAL);
        r.setPadding(0, Ui.dp(this, 5), 0, Ui.dp(this, 5));
        TextView l = Ui.body(this, label);
        l.setTextSize(android.util.TypedValue.COMPLEX_UNIT_SP, 14);
        r.addView(l, new LinearLayout.LayoutParams(Ui.dp(this, 52), ViewGroup.LayoutParams.WRAP_CONTENT));
        r.addView(control, new LinearLayout.LayoutParams(
                0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        return r;
    }

    private View buildColorSeg() {
        LinearLayout row = Ui.row(this);
        colorOn = segButton("彩色");
        colorOff = segButton("黑白");
        row.addView(colorOn, new LinearLayout.LayoutParams(0, Ui.dp(this, 40), 1f));
        row.addView(Ui.spacer(this, 1));
        row.addView(colorOff, new LinearLayout.LayoutParams(0, Ui.dp(this, 40), 1f));
        colorOn.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { setColor(true); }
        });
        colorOff.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { setColor(false); }
        });
        return row;
    }

    private View buildFillSeg() {
        LinearLayout row = Ui.row(this);
        fitBtn = segButton("适应");
        fillBtn = segButton("铺满");
        row.addView(fitBtn, new LinearLayout.LayoutParams(0, Ui.dp(this, 40), 1f));
        row.addView(Ui.spacer(this, 1));
        row.addView(fillBtn, new LinearLayout.LayoutParams(0, Ui.dp(this, 40), 1f));
        fitBtn.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { setFill(false); }
        });
        fillBtn.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { setFill(true); }
        });
        return row;
    }

    private Button segButton(String s) {
        Button b = Ui.ghost(this, s);
        b.setTextSize(android.util.TypedValue.COMPLEX_UNIT_SP, 14);
        b.setMinHeight(Ui.dp(this, 40));
        return b;
    }

    private void styleSeg(Button b, boolean on) {
        if (b == null) return;
        if (on) {
            b.setBackground(Ui.round(Ui.ACCENT, 12, this));
            b.setTextColor(Color.WHITE);
        } else {
            b.setBackground(Ui.outline(Color.WHITE, 0x22000000, 12, 1, this));
            b.setTextColor(Ui.INK);
        }
    }

    private void styleFillSeg() {
        styleSeg(fitBtn, !fill);
        styleSeg(fillBtn, fill);
    }

    private View buildCopiesRow() {
        LinearLayout row = Ui.row(this);
        row.setGravity(Gravity.CENTER_VERTICAL);
        minusBtn = segButton("−");
        plusBtn = segButton("+");
        copiesLabel = Ui.title(this, "1", 16);
        copiesLabel.setGravity(Gravity.CENTER);
        row.addView(minusBtn, new LinearLayout.LayoutParams(Ui.dp(this, 56), Ui.dp(this, 40)));
        row.addView(copiesLabel, new LinearLayout.LayoutParams(Ui.dp(this, 48), Ui.dp(this, 40)));
        row.addView(plusBtn, new LinearLayout.LayoutParams(Ui.dp(this, 56), Ui.dp(this, 40)));
        LinearLayout opt = optionRow("份数", row);
        minusBtn.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { setCopies(copies - 1); }
        });
        plusBtn.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { setCopies(copies + 1); }
        });
        return opt;
    }

    private View buildPagesRow() {
        LinearLayout row = Ui.row(this);
        row.setGravity(Gravity.CENTER_VERTICAL);
        pagesLabel = Ui.body(this, "全部页");
        pagesLabel.setTextColor(Ui.INK);
        pagesLabel.setTextSize(android.util.TypedValue.COMPLEX_UNIT_SP, 15);
        row.addView(pagesLabel, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        TextView chev = Ui.title(this, "›", 20);
        chev.setTextColor(0xFFB0B0B8);
        row.addView(chev);
        final LinearLayout opt = optionRow("页面", row);
        pagesOptionRow = opt;
        row.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { showOverlay(); }
        });
        opt.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { showOverlay(); }
        });
        return opt;
    }

    /** 图片可以一张一张往里加：系统选择器只选一张也行，多页照样凑得出来。 */
    private View buildAddRow() {
        LinearLayout row = Ui.row(this);
        row.setGravity(Gravity.CENTER_VERTICAL);
        addBtn = Ui.ghost(this, "＋ 再加一张");
        addBtn.setTextSize(android.util.TypedValue.COMPLEX_UNIT_SP, 13);
        addBtn.setMinHeight(Ui.dp(this, 38));
        row.addView(addBtn, new LinearLayout.LayoutParams(Ui.dp(this, 132), Ui.dp(this, 38)));
        TextView hint = Ui.body(this, "一张一页；相册里长按可以一次选多张");
        hint.setPadding(Ui.dp(this, 10), 0, 0, 0);
        row.addView(hint, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        addBtn.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { addMore(); }
        });
        row.setVisibility(kind == 101 ? View.VISIBLE : View.GONE);
        return row;
    }

    private void addMore() {
        if (kind != 101 || rendering) return;
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE);
        i.setType("image/*");
        i.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
        try {
            startActivityForResult(i, REQ_MORE);
        } catch (Exception e) {
            android.widget.Toast.makeText(this, "没有可用的相册", android.widget.Toast.LENGTH_SHORT).show();
        }
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        super.onActivityResult(req, res, data);
        if (req != REQ_MORE || res != RESULT_OK || data == null) return;
        int before = uris.size();
        if (data.getClipData() != null) {
            int n = data.getClipData().getItemCount();
            for (int k = 0; k < n; k++) uris.add(data.getClipData().getItemAt(k).getUri().toString());
        } else if (data.getData() != null) {
            uris.add(data.getData().toString());
        }
        if (uris.size() == before) return;
        pageIndex = before;
        prepare(false);
    }

    private void setCopies(int c) {
        copies = Math.max(1, Math.min(8, c));
        if (copiesLabel != null) copiesLabel.setText(String.valueOf(copies));
        updatePrintLabel();
    }

    private void updatePrintLabel() {
        if (printBtn == null) return;
        if (printed) {
            printBtn.setText("再打一份");
            return;
        }
        int n = activeCount();
        String s = "打印 · " + n + " 页" + (copies > 1 ? " × " + copies + " 份" : "");
        printBtn.setText(s);
        if (pagesLabel != null) {
            int total = pageCount();
            pagesLabel.setText(n == total ? ("全部 " + total + " 页") : ("已选 " + n + " / " + total + " 页"));
        }
    }

    private void setColor(boolean on) {
        if (color == on) return;
        color = on;
        styleSeg(colorOn, on);
        styleSeg(colorOff, !on);
        getSharedPreferences("xb", MODE_PRIVATE).edit().putBoolean("color_img", on).apply();
        prepare(true);
    }

    private void setFill(boolean on) {
        if (fill == on) return;
        fill = on;
        styleFillSeg();
        getSharedPreferences("xb", MODE_PRIVATE).edit().putBoolean("fill_img", on).apply();
        prepare(true);
    }

    // ---------------------------------------------------------- 全部页
    private LinearLayout buildOverlay() {
        LinearLayout wrap = new LinearLayout(this);
        wrap.setOrientation(LinearLayout.VERTICAL);
        wrap.setBackgroundColor(0xFFF2F3F5);

        LinearLayout head = Ui.row(this);
        head.setGravity(Gravity.CENTER_VERTICAL);
        head.setPadding(Ui.dp(this, 16), Ui.dp(this, 16), Ui.dp(this, 16), Ui.dp(this, 6));
        TextView t = Ui.title(this, "要打哪几页", 21);
        head.addView(t, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        Button done = Ui.primary(this, "完成");
        head.addView(done, new LinearLayout.LayoutParams(Ui.dp(this, 84), Ui.dp(this, 42)));
        wrap.addView(head);

        TextView hint = Ui.body(this, "点缩略图翻到那一页看大图；点「不打」这一页就不会打出去。");
        hint.setPadding(Ui.dp(this, 16), 0, Ui.dp(this, 16), Ui.dp(this, 8));
        wrap.addView(hint);

        ScrollView sc = new ScrollView(this);
        LinearLayout grid = new LinearLayout(this);
        grid.setOrientation(LinearLayout.VERTICAL);
        grid.setPadding(Ui.dp(this, 12), 0, Ui.dp(this, 12), Ui.dp(this, 24));
        grid.setId(android.R.id.list);
        sc.addView(grid);
        wrap.addView(sc, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));

        done.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { hideOverlay(); }
        });
        overlayGrid = grid;
        return wrap;
    }

    private LinearLayout overlayGrid;

    private void showOverlay() {
        overlay.setVisibility(View.VISIBLE);
        buildOverview();
    }

    private void hideOverlay() {
        overlay.setVisibility(View.GONE);
        updatePrintLabel();
        showPage(pageIndex);
    }

    // ---------------------------------------------------------- 准备页面
    private void prepare(final boolean rerender) {
        if (rendering) return;
        rendering = true;
        final int seq = ++renderSeq;
        setBusy(true);
        statusText.setTextColor(Ui.SUB);
        statusText.setText(rerender ? "正在按新设置重新渲染…" : "正在渲染…");
        final boolean[] oldSkip = skip;
        new Thread(new Runnable() {
            public void run() {
                try {
                    pages = new ArrayList<byte[]>();
                    colorPreviews = new ArrayList<Bitmap>();
                    pageLand = new ArrayList<Boolean>();
                    thumbCache.clear();
                    isColor = false;
                    buildPages();
                    ui.post(new Runnable() {
                        public void run() {
                            if (seq != renderSeq) return;
                            rendering = false;
                            int n = pageCount();
                            if (oldSkip != null && oldSkip.length == n) {
                                skip = oldSkip.clone();
                            } else {
                                skip = new boolean[n];
                            }
                            fillInfo();
                            showPage(Math.min(pageIndex, n - 1));
                            setBusy(false);
                            statusText.setText("确认无误就点下面的「打印」");
                            checkNet();
                        }
                    });
                } catch (final Exception e) {
                    ui.post(new Runnable() {
                        public void run() {
                            if (seq != renderSeq) return;
                            rendering = false;
                            setBusy(false);
                            statusText.setTextColor(Ui.WARN);
                            statusText.setText("准备失败：" + e.getMessage());
                        }
                    });
                }
            }
        }).start();
    }

    private void buildPages() throws Exception {
        if (kind == 104) {
            rawJob = Render.golden(getAssets());
            return;
        }
        if (kind == 100) {
            String t = text == null ? "" : text;
            if (t.trim().isEmpty()) t = "净印打印桥\n请在输入框里写点内容再打印。";
            List<byte[][]> rowsPages = Render.textPages(t, 11f, 12f);
            for (int i = 0; i < rowsPages.size(); i++) {
                logStatus("编码第 " + (i + 1) + "/" + rowsPages.size() + " 页…");
                pages.add(Pcl.page(rowsPages.get(i), Pcl.A4_W, mode, crd));
            }
            return;
        }
        if (kind == 103) {
            isColor = true;
            logStatus("生成彩色测试页…");
            Bitmap src = Render.colorTestBitmap();
            Render.ColorJob cj = Render.colorPageFromBitmap(src, 10f, false);
            src.recycle();
            pages.add(cj.page);
            colorPreviews.add(cj.preview);
            pageLand.add(cj.land);
            return;
        }
        if (kind == 105) {
            isColor = true;
            logStatus("生成色彩诊断页…");
            Bitmap src = Render.diagBitmap(getAssets());
            Render.ColorJob cj = Render.colorPageFromBitmap(src, 10f, false);
            src.recycle();
            pages.add(cj.page);
            colorPreviews.add(cj.preview);
            pageLand.add(cj.land);
            return;
        }
        if (kind == 106) {
            isColor = true;
            logStatus("生成横版测试页…");
            Bitmap src = Render.landscapeTestBitmap();
            Render.ColorJob cj = Render.colorPageFromBitmap(src, 4f, false, true);
            src.recycle();
            pages.add(cj.page);
            colorPreviews.add(cj.preview);
            pageLand.add(cj.land);
            return;
        }
        if (kind == 101) {
            isColor = color;
            for (int i = 0; i < uris.size(); i++) {
                logStatus("渲染第 " + (i + 1) + "/" + uris.size() + " 张…");
                Uri u = Uri.parse(uris.get(i));
                if (color) {
                    Render.ColorJob cj = Render.colorPage(getContentResolver(), u, 10f, fill);
                    pages.add(cj.page);
                    colorPreviews.add(cj.preview);
                    pageLand.add(cj.land);
                } else {
                    Render.Mono m = Render.imagePage(getContentResolver(), u, 10f, fill);
                    pages.add(Pcl.page(m.rows, m.width, mode, crd));
                    pageLand.add(m.land);
                }
            }
            return;
        }
        Uri uri = Uri.parse(uris.get(0));
        Render.pdfEach(getContentResolver(), uri, 10f, new Render.PdfSink() {
            public void onStatus(String s) { logStatus(s); }

            public void onPage(int index, int total, byte[][] rows, int widthDots, boolean land)
                    throws Exception {
                logStatus("编码第 " + (index + 1) + "/" + total + " 页…");
                pages.add(Pcl.page(rows, widthDots, mode, crd));
                pageLand.add(land);
            }
        });
    }

    private void logStatus(final String s) {
        ui.post(new Runnable() {
            public void run() { statusText.setText(s); }
        });
    }

    private void fillInfo() {
        int n = pageCount();
        long bytes = rawJob != null ? rawJob.length : 0;
        if (rawJob == null) for (int i = 0; i < pages.size(); i++) if (!isSkipped(i)) bytes += pages.get(i).length;
        String type = kind == 100 ? "文字" : kind == 101 ? "图片 " + uris.size() + " 张"
                : kind == 102 ? "PDF 全部页" : kind == 103 ? "彩色测试页"
                : kind == 106 ? "横版测试页" : kind == 105 ? "色彩诊断页" : "内置测试页";
        StringBuilder sb = new StringBuilder();
        sb.append("打印编号   #").append(String.format("%04d", jobNo)).append('\n');
        sb.append("内容       ").append(type).append('\n');
        int keep = activeCount();
        sb.append("页数       ").append(keep).append(" 页（每份）");
        if (keep != n) sb.append("  —— 共 ").append(n).append(" 页，删掉 ").append(n - keep).append(" 页");
        sb.append('\n');
        if (kind == 101) {
            sb.append("颜色       ").append(isColor ? "彩色 300dpi" : "黑白 600dpi").append('\n');
            sb.append("铺满       ").append(fill ? "铺满整页（裁边）" : "整张放进版心").append('\n');
        }
        sb.append("幅面       ")
          .append(isColor ? "A4 彩色 300dpi RGB（Bert 压缩）" : "A4 黑白 600dpi 1-bit")
          .append('\n');
        sb.append("作业大小   约 ").append(bytes / 1024).append(" KB\n");
        sb.append("发送到     ").append(host).append(":9100\n");
        String ssid = Net.ssid(this);
        String ip = Net.localIpFor(host);
        sb.append("手机网络   ");
        if (ip != null) {
            sb.append(ssid != null && Net.SSID.equals(ssid)
                    ? "已连 " + ssid : "和板子同一网段 " + ip);
        } else if (ssid == null) {
            sb.append("未连 WiFi（要连 ").append(Net.SSID).append("）");
        } else {
            sb.append(ssid).append("（要连 ").append(Net.SSID).append("）");
        }
        infoText.setText(sb.toString());
        updatePrintLabel();
    }

    private void checkNet() {
        final String ssid = Net.ssid(this);
        final String ip = Net.localIpFor(host);
        if (!Net.SSID.equals(ssid) && !Net.sameSubnet(ip, host)) {
            statusText.setTextColor(Ui.WARN);
            statusText.setText("手机现在没连 " + Net.SSID + "（当前 "
                    + (ssid == null ? "未连 WiFi" : ssid) + "）。连上热点再点「打印」。");
            return;
        }
        final String h = host;
        new Thread(new Runnable() {
            public void run() {
                final boolean ok = Board.probe(h, 4000).reachable;
                ui.post(new Runnable() {
                    public void run() {
                        if (!ok) {
                            statusText.setTextColor(Ui.WARN);
                            statusText.setText("连不上 " + h + "：板子没上电？或热点没连对。");
                        } else {
                            statusText.setTextColor(Ui.SUB);
                            statusText.setText("网络正常，确认无误就点下面的「打印」");
                        }
                    }
                });
            }
        }).start();
    }

    private int pageCount() {
        return rawJob != null ? 1 : Math.max(1, pages.size());
    }

    private int activeCount() {
        int n = pageCount();
        if (skip == null) return n;
        int k = 0;
        for (int i = 0; i < n; i++) if (i >= skip.length || !skip[i]) k++;
        return k;
    }

    private boolean isSkipped(int idx) {
        return skip != null && idx >= 0 && idx < skip.length && skip[idx];
    }

    private void toggleSkip(int idx) {
        if (skip == null || idx < 0 || idx >= skip.length) return;
        if (!skip[idx] && activeCount() <= 1) {
            statusText.setTextColor(Ui.WARN);
            statusText.setText("至少要留一页才能打印。");
            return;
        }
        skip[idx] = !skip[idx];
        fillInfo();
        showPage(pageIndex);
        buildOverview();
    }

    // ------------------------------------------------------------- 预览
    private void showPage(int idx) {
        int n = pageCount();
        if (idx < 0) idx = 0;
        if (idx >= n) idx = n - 1;
        pageIndex = idx;
        boolean multi = n > 1;
        if (pagerRow != null) pagerRow.setVisibility(multi ? View.VISIBLE : View.GONE);
        if (pagesOptionRow != null) pagesOptionRow.setVisibility((multi || kind == 102) ? View.VISIBLE : View.GONE);
        pageLabel.setText("第 " + (idx + 1) + " / " + n + " 页" + (isSkipped(idx) ? "（不打）" : ""));
        prevBtn.setEnabled(idx > 0);
        nextBtn.setEnabled(idx < n - 1);
        // 多页时把预览压矮一点，保证下面的圆点和翻页条不会被操作区挡住
        ViewGroup.LayoutParams tlp = thumb.getLayoutParams();
        tlp.height = Ui.dp(this, multi ? 250 : 340);
        thumb.setLayoutParams(tlp);
        updateDots(n);
        if (rawJob != null) {
            thumb.setImageDrawable(null);
            thumb.setBackgroundColor(0xFFEFEFF2);
            pageLabel.setText("内置测试页（原始字节，不可预览）");
            return;
        }
        if (isColor) {
            Bitmap b = idx < colorPreviews.size() ? colorPreviews.get(idx) : null;
            thumb.setImageBitmap(b);
            thumb.setBackgroundColor(Color.WHITE);
            return;
        }
        if (pages.isEmpty()) return;
        byte[][] rows = decodePreview(idx);
        if (rows != null) rows = Render.cropToContent(rows);
        Bitmap bmp = rows == null ? null : Render.previewBitmap(rows, 900);
        if (bmp != null && isLand(idx)) bmp = rotate90(bmp);
        if (bmp != null) thumb.setImageBitmap(bmp);
    }

    /** 这一页是不是横版（内容转 90° 打的）。 */
    private boolean isLand(int idx) {
        return idx >= 0 && idx < pageLand.size() && Boolean.TRUE.equals(pageLand.get(idx));
    }

    /** 光栅是竖的，但内容转了 90°；预览时转回来，看起来就是横版。 */
    private static Bitmap rotate90(Bitmap b) {
        android.graphics.Matrix m = new android.graphics.Matrix();
        m.postRotate(90);
        Bitmap r = Bitmap.createBitmap(b, 0, 0, b.getWidth(), b.getHeight(), m, true);
        if (r != b) b.recycle();
        return r;
    }

    private void updateDots(int n) {
        if (dots == null) return;
        dots.removeAllViews();
        dots.setVisibility(n > 1 && n <= 12 ? View.VISIBLE : View.GONE);
        if (n > 12 || n <= 1) return;              // 单页/太多页都不画点
        for (int i = 0; i < n; i++) {
            View v = new View(this);
            android.graphics.drawable.GradientDrawable g = new android.graphics.drawable.GradientDrawable();
            g.setShape(android.graphics.drawable.GradientDrawable.OVAL);
            g.setColor(i == pageIndex ? Ui.ACCENT : (i < skip.length && skip[i] ? 0xFFE0A0A0 : 0xFFD5D5DA));
            v.setBackground(g);
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(Ui.dp(this, 7), Ui.dp(this, 7));
            lp.setMargins(Ui.dp(this, 3), 0, Ui.dp(this, 3), 0);
            dots.addView(v, lp);
        }
    }

    private byte[][] decodePreview(int idx) {
        try {
            byte[] enc = pages.get(idx);
            return JobDecode.decodePage(enc, Pcl.A4_W, mode);
        } catch (Exception e) {
            return null;
        }
    }

    // ------------------------------------------------------------- 打印
    private void doPrint() {
        if (rendering || printing) return;
        if (printed) {
            printed = false;
            android.content.SharedPreferences sp = getSharedPreferences("xb", MODE_PRIVATE);
            jobNo = sp.getInt("job_seq", 0) + 1;
            sp.edit().putInt("job_seq", jobNo).apply();
            fillInfo();
        }
        if (rawJob == null && activeCount() <= 0) {
            statusText.setTextColor(Ui.WARN);
            statusText.setText("所有页都被删掉了，至少留一页。");
            return;
        }
        final int copiesNow = copies;
        final List<byte[]> jobs = new ArrayList<byte[]>();
        if (rawJob != null) {
            jobs.add(rawJob);
        } else {
            for (int i = 0; i < pages.size(); i++) {
                if (isSkipped(i)) continue;
                jobs.add(Pcl.job(java.util.Collections.singletonList(pages.get(i)),
                        "xb " + jobNo + "-" + (jobs.size() + 1)));
            }
        }
        final long[] totalBytes = {0};
        for (byte[] jb : jobs) totalBytes[0] += jb.length + 400;
        printing = true;
        setBusy(true);
        bar.setProgress(0);
        statusText.setTextColor(Ui.SUB);
        statusText.setText("共 " + jobs.size() + " 页 × " + copiesNow + " 份，准备发送…");
        final boolean[] preflight = {false};
        final Net.BridgeHold[] holdBox = {null};
        new Thread(new Runnable() {
            public void run() {
                try {
                    holdBox[0] = Net.BridgeHold.start(PreviewActivity.this, host, 12000);
                    Board.Status st = Board.probe(host, 4000);
                    if (!st.reachable) {
                        preflight[0] = true;
                        throw new Exception("连不上 " + host + "：板子没上电，或手机没连 PCLBRIDGE");
                    }
                    if (!st.ready) {
                        preflight[0] = true;
                        throw new Exception("打印机没就绪：查 USB 线和打印机电源");
                    }
                    if (st.portStatus >= 0 && (st.portStatus & 0x20) != 0) {
                        preflight[0] = true;
                        throw new Exception("打印机里没纸了：放一张纸再点打印");
                    }

                    if (Board.spoolAvailable(host, 1500)) {
                        final long[] lastUi = {0};
                        Board.SpoolProgress sp = new Board.SpoolProgress() {
                            public void onUpload(long sent, long totalUp) {
                                long now = System.currentTimeMillis();
                                if (now - lastUi[0] < 120) return;
                                lastUi[0] = now;
                                final int pm = (int) (sent * 500 / Math.max(totalUp, 1));
                                final String txt = "传到板子 " + (sent / 1024) + " / " + (totalUp / 1024) + " KB";
                                ui.post(new Runnable() {
                                    public void run() {
                                        bar.setProgress(pm);
                                        statusText.setText(txt);
                                    }
                                });
                            }

                            public void onPrint(int copy, int copies2, int page, int pages2) {
                                final int pm = 500 + (int) (((copy - 1) * (long) pages2 + (page - 1)) * 500
                                        / Math.max(1, copies2 * pages2));
                                final String txt = "板子在打：第 " + copy + "/" + copies2 + " 份，第 "
                                        + page + "/" + pages2 + " 页";
                                ui.post(new Runnable() {
                                    public void run() {
                                        bar.setProgress(pm);
                                        statusText.setText(txt);
                                    }
                                });
                            }
                        };
                        ui.post(new Runnable() {
                            public void run() {
                                statusText.setText("先整套传到板子，核对哈希…");
                            }
                        });
                        Board.spoolPrint(host, jobs, copiesNow, sp, 5000);
                        ui.post(new Runnable() {
                            public void run() {
                                bar.setProgress(1000);
                                statusText.setTextColor(Ui.OK);
                                statusText.setText("打完 #" + String.format("%04d", jobNo)
                                        + "：" + jobs.size() + " 页 × " + copiesNow + " 份（"
                                        + (totalBytes[0] / 1024) + " KB 已存进板子）。");
                                if (holdBox[0] != null) holdBox[0].stop();
                                printing = false;
                                setBusy(false);
                                printAgainUi();
                            }
                        });
                        return;
                    }

                    long[] sentSoFar = {0};
                    for (int c = 0; c < copiesNow; c++) {
                        for (int k = 0; k < jobs.size(); k++) {
                            final byte[] job = jobs.get(k);
                            final int pageK = k;
                            final long base = sentSoFar[0];
                            final long total = totalBytes[0];
                            final long[] last = {0};
                            Board.Progress cb = new Board.Progress() {
                                public void onProgress(long sent, long total2) {
                                    if (System.currentTimeMillis() - last[0] < 120) return;
                                    last[0] = System.currentTimeMillis();
                                    final int pm = (int) ((base + sent) * 1000 / Math.max(total, 1));
                                    final String txt = "第 " + (pageK + 1) + "/" + jobs.size()
                                            + " 页  " + ((base + sent) / 1024) + " / " + (total / 1024) + " KB";
                                    ui.post(new Runnable() {
                                        public void run() {
                                            bar.setProgress(pm);
                                            statusText.setText(txt);
                                        }
                                    });
                                }
                            };
                            ui.post(new Runnable() {
                                public void run() {
                                    statusText.setText("正在发第 " + (pageK + 1) + "/" + jobs.size() + " 页…");
                                }
                            });
                            Exception lastError = null;
                            boolean ok = false;
                            for (int attempt = 0; attempt < 2 && !ok; attempt++) {
                                try {
                                    if (frame) {
                                        try {
                                            new FrameTransport(host, 9100).send(job, "xb #" + jobNo, cb);
                                        } catch (Exception fe) {
                                            Board.send(host, job, 5000, cb);
                                        }
                                    } else {
                                        Board.send(host, job, 5000, cb);
                                    }
                                    ok = true;
                                } catch (Exception e) {
                                    lastError = e;
                                    try {
                                        Board.send(host, Pcl.cancel(), 3000, null);
                                    } catch (Exception ignore) {
                                    }
                                    if (attempt == 0) {
                                        final Exception ee = e;
                                        ui.post(new Runnable() {
                                            public void run() {
                                                statusText.setTextColor(Ui.WARN);
                                                statusText.setText("第 " + (pageK + 1) + " 页断了（"
                                                        + ee.getMessage() + "），重试中…");
                                            }
                                        });
                                        try { Thread.sleep(2000); } catch (InterruptedException ignore) { }
                                    }
                                }
                            }
                            if (!ok) throw lastError == null ? new Exception("发送失败") : lastError;
                            sentSoFar[0] += job.length;
                            final int done = k + 1;
                            ui.post(new Runnable() {
                                public void run() {
                                    bar.setProgress((int) (done * 1000 / Math.max(1, jobs.size())));
                                    statusText.setText("第 " + done + "/" + jobs.size()
                                            + " 页已发完，等打印机吃纸…");
                                }
                            });
                            if (done < jobs.size()) {
                                try { Thread.sleep(1500); } catch (InterruptedException ignore) { }
                            }
                        }
                    }
                    ui.post(new Runnable() {
                        public void run() {
                            bar.setProgress(1000);
                            statusText.setTextColor(Ui.OK);
                            statusText.setText("已发送 #" + String.format("%04d", jobNo)
                                    + "（" + jobs.size() + " 页，" + (sentSoFar[0] / 1024)
                                    + " KB）。看打印机出纸。");
                            if (holdBox[0] != null) holdBox[0].stop();
                            printing = false;
                            setBusy(false);
                            printAgainUi();
                        }
                    });
                } catch (final Exception e) {
                    if (!preflight[0]) {
                        try {
                            Board.send(host, Pcl.cancel(), 3000, null);
                        } catch (Exception ignore) {
                        }
                    }
                    if (holdBox[0] != null) holdBox[0].stop();
                    printing = false;
                    ui.post(new Runnable() {
                        public void run() {
                            statusText.setTextColor(Ui.WARN);
                            statusText.setText(preflight[0]
                                    ? ("没发出去：" + e.getMessage())
                                    : ("打印失败：" + e.getMessage()));
                            setBusy(false);
                        }
                    });
                }
            }
        }).start();
    }

    private void printAgainUi() {
        printed = true;
        printBtn.setText("再打一份");
    }

    // ------------------------------------------------------------- 总览
    private void buildOverview() {
        if (overlayGrid == null) return;
        overlayGrid.removeAllViews();
        if (rawJob != null) {
            overlayGrid.addView(Ui.body(this, "内置测试页是整份原始字节，拆不开，只能在上面单页看。"));
            return;
        }
        final int n = pageCount();
        overlayGrid.addView(Ui.body(this, "正在生成 " + n + " 页缩略图…"));
        new Thread(new Runnable() {
            public void run() {
                final Bitmap[] bmps = new Bitmap[n];
                for (int i = 0; i < n; i++) {
                    Bitmap b = thumbCache.get(i);
                    if (b == null && isColor && i < colorPreviews.size()) {
                        b = colorPreviews.get(i);
                        thumbCache.put(i, b);
                    }
                    if (b == null) {
                        byte[][] rows = decodePreview(i);
                        b = rows == null ? null : Render.previewBitmap(rows, 320);
                        if (b != null && isLand(i)) b = rotate90(b);
                        if (b != null) thumbCache.put(i, b);
                    }
                    bmps[i] = b;
                }
                ui.post(new Runnable() {
                    public void run() { fillGrid(bmps); }
                });
            }
        }).start();
    }

    private void fillGrid(Bitmap[] bmps) {
        overlayGrid.removeAllViews();
        LinearLayout row = null;
        for (int i = 0; i < bmps.length; i++) {
            if (i % 3 == 0) {
                row = new LinearLayout(this);
                row.setOrientation(LinearLayout.HORIZONTAL);
                LinearLayout.LayoutParams rp = new LinearLayout.LayoutParams(
                        ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
                rp.topMargin = Ui.dp(this, 6);
                overlayGrid.addView(row, rp);
            }
            row.addView(tile(i, bmps[i]),
                    new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        }
    }

    private View tile(final int idx, Bitmap bmp) {
        final boolean sk = isSkipped(idx);
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(Ui.dp(this, 4), Ui.dp(this, 4), Ui.dp(this, 4), Ui.dp(this, 4));
        ImageView iv = new ImageView(this);
        iv.setAdjustViewBounds(true);
        iv.setScaleType(ImageView.ScaleType.FIT_CENTER);
        iv.setBackgroundColor(Color.WHITE);
        if (bmp != null) iv.setImageBitmap(bmp);
        iv.setAlpha(sk ? 0.25f : 1f);
        box.addView(iv, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, Ui.dp(this, 200)));
        TextView tv = Ui.body(this, "第 " + (idx + 1) + " 页" + (sk ? " · 不打" : ""));
        tv.setGravity(Gravity.CENTER);
        if (sk) tv.setTextColor(Ui.WARN);
        box.addView(tv);
        Button del = Ui.ghost(this, sk ? "恢复" : "不打");
        del.setTextSize(android.util.TypedValue.COMPLEX_UNIT_SP, 12);
        del.setMinHeight(Ui.dp(this, 34));
        if (sk) del.setTextColor(Ui.ACCENT);
        box.addView(del, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, Ui.dp(this, 36)));
        del.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { toggleSkip(idx); }
        });
        box.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) {
                showPage(idx);
                hideOverlay();
            }
        });
        return box;
    }

    // ------------------------------------------------------------- 杂项
    private void setBusy(boolean b) {
        if (printBtn != null) printBtn.setEnabled(!b);
        if (backBtn != null) backBtn.setEnabled(!b);
        if (colorOn != null) colorOn.setEnabled(!b);
        if (colorOff != null) colorOff.setEnabled(!b);
        if (fitBtn != null) fitBtn.setEnabled(!b);
        if (fillBtn != null) fillBtn.setEnabled(!b);
        if (minusBtn != null) minusBtn.setEnabled(!b);
        if (plusBtn != null) plusBtn.setEnabled(!b);
        if (b) bar.setVisibility(View.VISIBLE);
    }
}