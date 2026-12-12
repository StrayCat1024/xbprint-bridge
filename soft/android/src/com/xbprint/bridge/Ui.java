package com.xbprint.bridge;

import android.content.Context;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.text.InputType;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;

final class Ui {
    static final int INK = 0xFF1B1B1F;
    static final int SUB = 0xFF6B6B73;
    static final int ACCENT = 0xFF2F6FED;
    static final int OK = 0xFF12805C;
    static final int WARN = 0xFFB3261E;

    private Ui() {}

    static int dp(Context c, float v) {
        return (int) (v * c.getResources().getDisplayMetrics().density + 0.5f);
    }

    static GradientDrawable round(int fill, float radiusDp, Context c) {
        GradientDrawable d = new GradientDrawable();
        d.setColor(fill);
        d.setCornerRadius(dp(c, radiusDp));
        return d;
    }

    static GradientDrawable outline(int fill, int stroke, float radiusDp, int strokeDp, Context c) {
        GradientDrawable d = round(fill, radiusDp, c);
        d.setStroke(dp(c, strokeDp), stroke);
        return d;
    }

    static TextView title(Context c, String s, float sizeSp) {
        TextView t = new TextView(c);
        t.setText(s);
        t.setTextColor(INK);
        t.setTextSize(TypedValue.COMPLEX_UNIT_SP, sizeSp);
        t.setIncludeFontPadding(false);
        return t;
    }

    static TextView body(Context c, String s) {
        TextView t = new TextView(c);
        t.setText(s);
        t.setTextColor(SUB);
        t.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        t.setLineSpacing(dp(c, 3), 1f);
        return t;
    }

    static TextView mono(Context c, String s) {
        TextView t = new TextView(c);
        t.setText(s);
        t.setTextColor(INK);
        t.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12.5f);
        t.setTypeface(android.graphics.Typeface.MONOSPACE);
        t.setLineSpacing(dp(c, 3), 1f);
        return t;
    }

    static Button primary(Context c, String s) {
        Button b = new Button(c);
        b.setText(s);
        b.setTextSize(TypedValue.COMPLEX_UNIT_SP, 16);
        b.setTextColor(Color.WHITE);
        b.setAllCaps(false);
        b.setGravity(Gravity.CENTER);
        b.setBackground(round(ACCENT, 14, c));
        b.setMinHeight(dp(c, 52));
        b.setStateListAnimator(null);
        return b;
    }

    static Button ghost(Context c, String s) {
        Button b = new Button(c);
        b.setText(s);
        b.setTextSize(TypedValue.COMPLEX_UNIT_SP, 15);
        b.setTextColor(INK);
        b.setAllCaps(false);
        b.setGravity(Gravity.CENTER);
        b.setBackground(outline(Color.WHITE, 0x22000000, 14, 1, c));
        b.setMinHeight(dp(c, 48));
        b.setStateListAnimator(null);
        return b;
    }

    static EditText edit(Context c, String hint, String value, int inputType) {
        EditText e = new EditText(c);
        e.setHint(hint);
        e.setText(value);
        e.setTextSize(TypedValue.COMPLEX_UNIT_SP, 15);
        e.setInputType(inputType);
        e.setTextColor(INK);
        e.setHintTextColor(0xFF9A9AA2);
        e.setBackground(outline(0xFFF7F7F9, 0x22000000, 10, 1, c));
        e.setPadding(dp(c, 12), dp(c, 10), dp(c, 12), dp(c, 10));
        return e;
    }

    static LinearLayout card(Context c) {
        LinearLayout l = new LinearLayout(c);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(dp(c, 16), dp(c, 14), dp(c, 16), dp(c, 16));
        l.setBackground(outline(Color.WHITE, 0x14000000, 16, 1, c));
        return l;
    }

    static View spacer(Context c, int h) {
        View v = new View(c);
        v.setLayoutParams(new LinearLayout.LayoutParams(1, dp(c, h)));
        return v;
    }

    static LinearLayout row(Context c) {
        LinearLayout r = new LinearLayout(c);
        r.setOrientation(LinearLayout.HORIZONTAL);
        return r;
    }
}
