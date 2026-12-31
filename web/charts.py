# =============================================================================
#  مشروع SepsisGuard — نظام الإنذار المبكر لإنتان الدم
#  الملف: web/charts.py
#  الوظيفة: توليد رسوم SVG مباشرة على الخادم (بلا مكتبات رسم وبلا إنترنت)،
#           مثل مخطط تطوّر خطر المريض عبر الزمن وأعمدة توزيع الخطورة.
# =============================================================================

from __future__ import annotations  # توقيعات أنواع حديثة

from html import escape  # تهريب النصوص داخل SVG

# ألوان مستويات الخطورة (تطابق agent/report.py)
RISK_COLORS = {"منخفض": "#2ecc71", "متوسط": "#f1c40f", "مرتفع": "#e67e22", "حرِج جداً": "#e74c3c"}


def risk_color(level: str) -> str:
    """يعيد لون مستوى الخطورة (أو لون رمادي افتراضي)."""
    return RISK_COLORS.get(level, "#8899bb")


def risk_line_chart(series: list[dict], width: int = 760, height: int = 220) -> str:
    """يرسم خط تطوّر احتمال الإنتان عبر الزمن مع نقاط ملوّنة بمستوى الخطورة.

    series: قائمة عناصر {created_at, probability, risk_level}
    """
    if not series:  # لا بيانات
        return ('<div class="empty-chart">لا توجد قياسات بعد — نفّذ تحليلاً ليظهر المنحنى.</div>')

    pad_l, pad_r, pad_t, pad_b = 46, 16, 16, 34  # هوامش الرسم
    inner_w = width - pad_l - pad_r  # عرض منطقة الرسم
    inner_h = height - pad_t - pad_b  # ارتفاع منطقة الرسم

    n = len(series)  # عدد النقاط
    step = inner_w / max(n - 1, 1)  # التباعد الأفقي

    def px(i: int) -> float:  # الإحداثي الأفقي
        return pad_l + (i * step if n > 1 else inner_w / 2)

    def py(p: float) -> float:  # الإحداثي العمودي (0% أسفل، 100% أعلى)
        return pad_t + (1 - max(0.0, min(1.0, p))) * inner_h

    pts = [(px(i), py(float(item["probability"]))) for i, item in enumerate(series)]  # النقاط
    line = " ".join("%.1f,%.1f" % pt for pt in pts)  # مسار الخط
    area = ("%.1f,%.1f " % (pts[0][0], pad_t + inner_h)) + line + \
           (" %.1f,%.1f" % (pts[-1][0], pad_t + inner_h))  # منطقة التظليل

    parts: list[str] = [  # مكوّنات الرسم
        '<svg class="chart" viewBox="0 0 %d %d" preserveAspectRatio="none" role="img">' % (width, height),
    ]
    # شبكة أفقية + تسميات النسب
    for frac in (0.0, 0.25, 0.5, 0.75, 1.0):  # خطوط الشبكة
        y = py(frac)  # الموضع
        parts.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" class="grid"/>' % (pad_l, y, width - pad_r, y))
        parts.append('<text x="%d" y="%.1f" class="axis">%d%%</text>' % (pad_l - 8, y + 4, int(frac * 100)))
    # عتبة 50% (قرار الإنذار)
    parts.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" class="threshold"/>' % (pad_l, py(0.5), width - pad_r, py(0.5)))
    parts.append('<polygon points="%s" class="area"/>' % area)  # التظليل
    parts.append('<polyline points="%s" class="line"/>' % line)  # الخط
    for i, (x, y) in enumerate(pts):  # النقاط
        color = risk_color(series[i]["risk_level"])  # لون النقطة
        label = escape(str(series[i]["created_at"])[:16])  # التلميح
        parts.append('<circle cx="%.1f" cy="%.1f" r="4.5" fill="%s"><title>%s — %d%%</title></circle>'
                     % (x, y, color, label, round(float(series[i]["probability"]) * 100)))
    # تسميات الوقت (أول وآخر نقطة)
    parts.append('<text x="%d" y="%d" class="axis" text-anchor="start">%s</text>'
                 % (pad_l, height - 10, escape(str(series[0]["created_at"])[5:16])))
    if n > 1:  # آخر نقطة
        parts.append('<text x="%d" y="%d" class="axis" text-anchor="end">%s</text>'
                     % (width - pad_r, height - 10, escape(str(series[-1]["created_at"])[5:16])))
    parts.append('</svg>')  # الإغلاق
    return "".join(parts)  # الدمج


def distribution_bars(distribution: dict, total: int | None = None) -> str:
    """يرسم أعمدة أفقية لتوزيع الحالات على مستويات الخطورة."""
    order = ["حرِج جداً", "مرتفع", "متوسط", "منخفض"]  # الترتيب من الأخطر
    total = total if total else sum(distribution.values()) or 1  # المجموع
    rows: list[str] = []  # الصفوف
    for level in order:  # المرور على المستويات
        count = int(distribution.get(level, 0))  # العدد
        pct = (count / total) * 100  # النسبة
        rows.append(
            '<div class="dist-row">'
            '<span class="dist-label">%s</span>'
            '<span class="dist-track"><span class="dist-fill" style="width:%.1f%%;background:%s"></span></span>'
            '<span class="dist-count">%d</span>'
            '</div>' % (escape(level), pct, risk_color(level), count)
        )
    return '<div class="dist">' + "".join(rows) + '</div>'  # الدمج
