# =============================================================================
#  مُولّد ملف PDF الشامل لشرح مشروع SepsisGuard كاملاً (خط أميري)
#  يقرأ الكود الفعلي من ملفات المشروع ويعرضه بترقيم الأسطر مع الشرح،
#  ثم يحوّله إلى PDF عبر Edge/Chrome headless.
# =============================================================================
from __future__ import annotations

import base64
import html as html_lib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # مجلد المشروع
FONTS = ROOT / "docs" / "fonts"  # مجلد الخطوط
FIG = ROOT / "figures"  # مجلد الرسوم


def b64(path: Path) -> str:  # ترميز ملف Base64 لتضمينه في HTML
    return base64.b64encode(path.read_bytes()).decode("ascii")


def esc(text: str) -> str:  # تهريب رموز HTML للحفاظ على الكود كما هو
    return html_lib.escape(text)


def code_block(source: str) -> str:  # يبني كتلة كود بترقيم أسطر
    lines = source.replace("\r\n", "\n").rstrip("\n").split("\n")  # تقسيم إلى أسطر
    span = ['<span class="ln">%s</span>' % (esc(ln) if ln.strip() else "&nbsp;") for ln in lines]  # كل سطر عنصر
    return '<pre class="code">' + "".join(span) + "</pre>"  # إرجاع الكتلة


def file_section(title: str, relpath: str, intro_html: str) -> str:  # قسم ملف كامل
    path = ROOT / relpath  # المسار
    code = esc(path.read_text(encoding="utf-8"))  # قراءة الكود وتهريبه
    lines = code.replace("\r\n", "\n").rstrip("\n").split("\n")  # أسطر الكود
    spans = ['<span class="ln">%s</span>' % (ln if ln.strip() else "&nbsp;") for ln in lines]  # ترقيم
    block = '<pre class="code">' + "".join(spans) + "</pre>"  # الكتلة
    return f"""
    <section class="newpage">
      <h3 class="filehead">{title}</h3>
      <div class="path">{relpath} · {len(lines)} سطر</div>
      {intro_html}
      {block}
    </section>
    """  # تكوين القسم


# ---------------------------------------------------------------------------
# 1) تحميل الخطوط والصور
# ---------------------------------------------------------------------------
fonts = {  # الخطوط الأربعة
    "REG": b64(FONTS / "Amiri-Regular.ttf"),
    "BOLD": b64(FONTS / "Amiri-Bold.ttf"),
    "ITAL": b64(FONTS / "Amiri-Italic.ttf"),
    "BOLDITAL": b64(FONTS / "Amiri-BoldItalic.ttf"),
}

FIGURES = [  # جميع الرسوم مع تعليقاتها
    ("01_target_distribution.png", "توزيع الهدف (إنتان / بدون) على مستوى الساعات"),
    ("02_missing_before_after.png", "نسبة القيم المفقودة قبل وبعد المعالجة"),
    ("03_vitals_by_label.png", "النبض ومتوسط الضغط واللاكتات حسب وجود الإنتان"),
    ("04_correlation_heatmap.png", "مصفوفة ارتباط الميزات"),
    ("05_feature_correlation.png", "ارتباط كل ميزة بالهدف"),
    ("06_sirs_qsofa.png", "توزيع درجات SIRS و qSOFA حسب الحالة"),
    ("07_roc_curves.png", "منحنيات ROC للنماذج الأربعة"),
    ("08_pr_curves.png", "منحنيات Precision-Recall"),
    ("09_calibration_confusion.png", "منحنى المعايرة + مصفوفة الالتباس"),
    ("10_model_comparison.png", "مقارنة أداء النماذج"),
    ("12_shap_summary.png", "SHAP Summary — أثر كل مؤشر"),
    ("13_shap_importance.png", "أهمية الميزات المتوسطة (SHAP bar)"),
    ("14_shap_force_high_risk.png", "SHAP Force Plot لمريض عالي الخطر"),
]
fig_html = ""  # بناء معرض الرسوم
for fname, cap in FIGURES:
    fig_html += f'<div class="imgbox"><img src="data:image/png;base64,{b64(FIG / fname)}" /><div class="cap">{cap}</div></div>'

# ---------------------------------------------------------------------------
# 2) خلايا الـ Notebook (الكود بالتفصيل)
# ---------------------------------------------------------------------------
nb = json.loads((ROOT / "project.ipynb").read_text(encoding="utf-8"))  # قراءة الدفتر
nb_html = ""  # بناء أقسام الدفتر
caption = "بداية الدفتر"  # عنوان الخلية الحالية
code_index = 0  # عدّاد خلايا الكود
for cell in nb["cells"]:  # المرور على الخلايا
    if cell["cell_type"] == "markdown":  # خلية نصية
        for line in cell["source"]:  # أول سطر عنوان
            line = line.strip()  # تنظيف
            if line:  # أول سطر غير فارغ
                caption = line.lstrip("# ").strip()  # احفظه كعنوان
                break  # توقف
    elif cell["cell_type"] == "code":  # خلية كود
        code_index += 1  # زيادة العدّاد
        src = "".join(cell["source"])  # الكود
        if not src.strip():  # تخطّي الفارغ
            continue  # تابع
        nb_html += f'<div class="cap-title">الخلية {code_index}: {esc(caption)}</div>' + code_block(src)  # إضافة

# ---------------------------------------------------------------------------
# 3) قوالب الأقسام النصية
# ---------------------------------------------------------------------------
INTRO_CONFIG = """
  <div class="card"><b>الهدف من الملف:</b> المرجع الموحّد لكل الشيء: قوائم الميزات، أسماؤها العربية،
  وحداتها، ونطاقاتها الطبيعية، وخيارات الجنس. يستورده كل من الدفتر والـ API لتفادي تكرار التعريفات.</div>
  <ul class="tick">
    <li><code>MODEL_FEATURES</code>: الترتيب النهائي للميزات (يجب أن يتطابق في التدريب والتنبؤ).</li>
    <li><code>FEATURE_LABELS / FEATURE_UNITS</code>: الأسماء العربية والوحدات للعرض في الواجهة والتقرير.</li>
    <li><code>NORMAL_RANGES</code>: حدود طبيعية تُستخدم لتوليد عبارات التفسير (مرتفع/منخفض).</li>
  </ul>
"""
INTRO_SIMULATE = """
  <div class="card"><b>الهدف من الملف:</b> توليد بيانات محاكاة واقعية بنمط PhysioNet-2019، لأن ملف Kaggle
  يحتاج توكن. الدالة <code>generate_raw_dataset</code> تبني مسار تدهور فسيولوجي لكل مريض وتضع
  <code>SepsisLabel</code>، وتُدخل نقصاً واقعياً وحالات مُلبِسة.</div>
  <ul class="tick">
    <li>لكل مريض خط أساس (base) ومتغيّر شدّة كامن <code>s(t)</code> يحكم استجابة العلامات الحيوية والتحاليل.</li>
    <li>جدول قياس التحاليل متقطّع (كل 6–12 ساعة) فينتج نقص واقعي.</li>
    <li>25% من غير المصابين لديهم التهاب/SIRS بلا إنتان — حالات مُلبِسة تقلّل الأداء المثالي.</li>
  </ul>
"""
INTRO_FEATURES = """
  <div class="card"><b>الهدف من الملف:</b> خط التنظيف والهندسة الطبية، ويستخدمه الدفتر والـ API معاً.</div>
  <ul class="tick">
    <li><code>sort_and_drop_duplicates</code>: ترتيب حسب (المريض، الساعة) وحذف التكرار — شرط التعويض الزمني.</li>
    <li><code>impute_missing_per_patient</code>: Forward/Backward-Fill لكل مريض ثم <b>IterativeImputer</b>.</li>
    <li><code>clip_outliers</code>: تثبيت الشواذ بـ IQR (سياج 3×) دون حذف المرضى.</li>
    <li><code>add_clinical_features</code>: Shock Index · Pulse Pressure · SIRS · qSOFA · MAP والمؤشرات الثنائية.</li>
  </ul>
"""
INTRO_EXPLAINER = """
  <div class="card"><b>الهدف من الملف:</b> تفسير قرار النموذج بـ SHAP لمريض واحد، وترجمة المساهمات إلى
  عبارات عربية، وتوليد صورة Force Plot.</div>
  <ul class="tick">
    <li><code>describe_feature</code>: يحوّل قيمة إلى وصف (مرتفع/منخفض/طبيعي) مع الوحدة.</li>
    <li><code>explain_row</code>: يحسب SHAP (شجري أو خطي)، يرتّب المساهمات، ويختار الأسباب حسب اتجاه الخطر
        (عوامل ترفع أو تخفض الخطر).</li>
    <li><code>_fallback_bar_image</code>: رسم بديل عند تعذّر Force Plot.</li>
  </ul>
"""
INTRO_PUBMED = """
  <div class="card"><b>الهدف من الملف:</b> أداة الأدلة العلمية — البحث في PubMed عبر واجهة E-utilities
  المجانية (esearch ثم efetch).</div>
  <ul class="tick">
    <li><code>build_query</code>: يحوّل المؤشرات غير الطبيعية لمصطلحات إنجليزية دقيقة.</li>
    <li><code>search_pubmed</code>: يجلب المعرّفات (PMID) ثم التفاصيل (عنوان/مجلة/سنة/رابط).</li>
    <li><code>parallel_searches</code>: تشغيل عدة استعلامات بالتوازي.</li>
  </ul>
"""
INTRO_OPENFDA = """
  <div class="card"><b>الهدف من الملف (اختياري):</b> الاستعلام من OpenFDA عن معلومات المضادات الحيوية
  (دواعي الاستعمال، التحذيرات، التفاعلات).</div>
  <ul class="tick">
    <li><code>drug_label_info</code>: ملخص الملصق الرسمي لدواء.</li>
    <li><code>adverse_event_summary</code>: عدد تقارير الأحداث الضائرة.</li>
  </ul>
"""
INTRO_REPORT = """
  <div class="card"><b>الهدف من الملف:</b> عقل الوكيل — يدمج النموذج + SHAP + PubMed + OpenFDA في تقرير واحد.</div>
  <ul class="tick">
    <li><code>clinical_findings</code>: يستخرج qSOFA/SIRS/مؤشر الصدمة/المؤشرات الشاذة.</li>
    <li><code>rule_based_guidance</code>: توصيات مبنية على إرشادات Surviving Sepsis Campaign.</li>
    <li><code>build_report</code>: يصيغ التقرير النهائي بالعربية موثّقاً بالمراجع.</li>
    <li><code>analyze_case</code>: الدالة التي يستدعيها الـ API لتشغيل الوكيل كاملاً.</li>
  </ul>
"""
INTRO_APP = """
  <div class="card"><b>الهدف من الملف:</b> خدمة FastAPI — تحمّل النماذج، وتوفّر مسارات التنبؤ، ومسار الوكيل
  الكامل <code>/agent/analyze</code>، وتخدم الواجهة العربية.</div>
  <ul class="tick">
    <li><code>PatientInput</code>: تحقّق Pydantic من صحة كل المدخلات قبل وصولها للنموذج.</li>
    <li><code>/predict</code> و <code>/predict/all</code>: تنبؤ بنموذج أو بالنماذج الأربعة.</li>
    <li><code>/agent/analyze</code>: يستدعي <code>analyze_case</code> ويعيد النسبة والأسباب والمراجع والتقرير.</li>
  </ul>
"""
INTRO_TEMPLATE = """
  <div class="card"><b>الهدف من الملف:</b> الواجهة العربية RTL — تجمع القيم وتستدعي الوكيل وتعرض النتائج
  في تبويبات. (كود الواجهة غير مطلوب حفظه لكن نُدرجه كاملاً للاكتمال.)</div>
"""
INTRO_EXEC = """
  <div class="card"><b>الهدف من الملف:</b> ينفّذ خلايا الدفتر ويحفظ المخرجات داخله (يُشغَّل مرة عند البناء).</div>
"""
INTRO_BUILD = """
  <div class="card"><b>الهدف من الملف:</b> يبني ملف <code>project.ipynb</code> برمجياً (الخلايا النصية
  وخلايا الكود بالتعليقات العربية). نُدرجه للاكتمال؛ وهو المولّد لكل خلايا الدفتر المعروضة في القسم السابق.</div>
"""

# ---------------------------------------------------------------------------
# 4) قالب HTML الكامل
# ---------------------------------------------------------------------------
TEMPLATE = r"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8" />
<title>SepsisGuard — الشرح الشامل مع الكود</title>
<style>
  @font-face { font-family:'Amiri'; src:url(data:font/ttf;base64,@@REG@@) format('truetype'); font-weight:400; font-style:normal; }
  @font-face { font-family:'Amiri'; src:url(data:font/ttf;base64,@@BOLD@@) format('truetype'); font-weight:700; font-style:normal; }
  @font-face { font-family:'Amiri'; src:url(data:font/ttf;base64,@@ITAL@@) format('truetype'); font-weight:400; font-style:italic; }
  @font-face { font-family:'Amiri'; src:url(data:font/ttf;base64,@@BOLDITAL@@) format('truetype'); font-weight:700; font-style:italic; }

  @page { size:A4; margin:15mm 14mm 14mm 14mm; }
  * { box-sizing:border-box; -webkit-print-color-adjust:exact; print-color-adjust:exact; }
  html,body { margin:0; padding:0; }
  body { font-family:'Amiri', serif; color:#1b2438; font-size:13pt; line-height:1.85; direction:rtl; }
  h1,h2,h3,h4 { font-family:'Amiri', serif; line-height:1.4; }
  p { margin:0 0 7px; text-align:justify; }
  .muted { color:#69758c; }
  .center { text-align:center; }
  a { color:#0f5f8a; text-decoration:none; }

  /* الغلاف */
  .cover { page-break-after:always; }
  .cover-card { position:relative; border-radius:20px; overflow:hidden; color:#eef4ff;
    background:radial-gradient(900px 500px at 85% -10%, #1c3a63 0%, #0b1220 60%), #0b1220;
    padding:32mm 20mm 18mm; min-height:252mm; border:1px solid #24365a; }
  .cover-card:before { content:""; position:absolute; inset:14px; border:1px solid rgba(212,175,55,.55); border-radius:14px; pointer-events:none; }
  .kicker { letter-spacing:1px; color:#7fd7ff; font-size:12pt; margin-bottom:6mm; }
  .cover h1 { font-size:50pt; margin:0 0 4mm; font-weight:700; }
  .cover h1 .dot { color:#d4af37; }
  .cover .sub { font-size:16pt; color:#cfe0ff; margin:0 0 6mm; }
  .rule { height:3px; width:120px; background:linear-gradient(90deg,#d4af37,#7fd7ff); border-radius:3px; margin:5mm 0; }
  .cover .lead { font-size:13pt; color:#aab8d6; max-width:160mm; }
  .meta-grid { display:grid; grid-template-columns:1fr 1fr; gap:6mm; margin-top:10mm; }
  .meta { background:rgba(255,255,255,.05); border:1px solid #2b3f68; border-radius:12px; padding:4.5mm 6mm; }
  .meta .k { color:#8fb3ff; font-size:11pt; }
  .meta .v { font-size:14pt; font-weight:700; color:#fff; }
  .cover .foot { position:absolute; bottom:12mm; right:20mm; left:20mm; display:flex; justify-content:space-between; color:#8194b8; font-size:10pt; border-top:1px solid #24365a; padding-top:4mm; }

  /* الأقسام */
  h2.sec { font-size:19pt; margin:0 0 2mm; padding-bottom:2mm; border-bottom:2px solid #e7ecf6; position:relative; }
  h2.sec .num { display:inline-block; min-width:10mm; height:10mm; line-height:10mm; text-align:center; background:#0b1220; color:#fff; border-radius:50%; font-size:11pt; margin-left:4mm; }
  h2.sec:after { content:""; position:absolute; bottom:-2px; right:0; width:60px; height:2px; background:#d4af37; }
  h3 { font-size:15pt; color:#0b2545; margin:6mm 0 2mm; }
  h3.filehead { font-size:15pt; background:#0b1220; color:#fff; display:inline-block; padding:1.5mm 5mm; border-radius:8px; margin:0 0 1mm; }
  .path { font-family:'Consolas',monospace; direction:ltr; text-align:left; color:#69758c; font-size:10pt; margin-bottom:3mm; }
  .newpage { page-break-before:always; }
  ul.tick { list-style:none; padding:0; margin:2mm 0; }
  ul.tick li { padding:1.6mm 7mm 1.6mm 0; position:relative; }
  ul.tick li:before { content:"◆"; color:#d4af37; position:absolute; right:0; top:1.6mm; font-size:8pt; }

  .card { background:#f7f9fd; border:1px solid #e2e9f5; border-radius:12px; padding:4mm 6mm; margin:4mm 0; }
  .callout { background:linear-gradient(90deg,#fff8e6,#fffdf7); border:1px solid #efdca6; border-right:5px solid #d4af37; border-radius:10px; padding:3.5mm 6mm; margin:4mm 0; }
  .callout.blue { background:linear-gradient(90deg,#eef6ff,#fbfdff); border-color:#bcd8f5; border-right-color:#2f80ed; }
  .callout.red { background:linear-gradient(90deg,#fff0ee,#fffafa); border-color:#f3c6c0; border-right-color:#e74c3c; }

  table { width:100%; border-collapse:collapse; margin:4mm 0; font-size:11pt; }
  th,td { border:1px solid #dbe3f0; padding:2.2mm 3mm; text-align:center; }
  thead th { background:#0b1220; color:#fff; font-weight:700; }
  tbody tr:nth-child(even) { background:#f4f7fc; }
  td.r { text-align:right; }
  .best { color:#0f7a3d; font-weight:700; }

  .flow { display:flex; gap:2.5mm; margin:4mm 0; }
  .step { flex:1; background:#fff; border:1px solid #e2e9f5; border-radius:11px; padding:3.5mm 2.5mm; text-align:center; }
  .step .circle { width:9mm; height:9mm; line-height:9mm; border-radius:50%; background:#0b1220; color:#fff; margin:0 auto 1.6mm; font-weight:700; font-size:10pt; }
  .step .t { font-weight:700; color:#0b2545; font-size:11pt; }
  .step .d { color:#69758c; font-size:9.5pt; }
  .grid2 { display:grid; grid-template-columns:1fr 1fr; gap:4mm; }
  .imgbox { border:1px solid #e2e9f5; border-radius:12px; padding:2.5mm; background:#fff; margin:4mm 0; }
  .imgbox img { width:100%; display:block; border-radius:8px; }
  .cap { color:#69758c; font-size:10pt; text-align:center; margin-top:2mm; }
  .cap-title { font-weight:700; color:#0b2545; background:#eef2f8; border-right:4px solid #d4af37; border-radius:7px; padding:1.5mm 4mm; margin:4mm 0 1mm; font-size:12pt; }
  code { font-family:'Consolas','Courier New',monospace; background:#eef2f8; border:1px solid #e0e7f3; border-radius:5px; padding:0 3px; font-size:10pt; direction:ltr; display:inline-block; }
  pre.code { direction:ltr; text-align:left; background:#0d1626; color:#dbe7ff; border:1px solid #1c2b47; border-radius:10px;
    margin:3mm 0; padding:3.5mm 0; font-family:'Consolas','Courier New',monospace; font-size:8.4pt; line-height:1.5;
    white-space:pre-wrap; word-break:break-word; counter-reset:line; }
  pre.code .ln { display:block; padding:0 4mm 0 13mm; position:relative; }
  pre.code .ln:before { counter-increment:line; content:counter(line); position:absolute; left:0; top:0; width:11mm;
    text-align:right; color:#5d7099; border-right:1px solid #1c2b47; padding-right:2mm; }
  pre.shell { direction:ltr; text-align:left; background:#0b1220; color:#cfe3ff; border-radius:10px; padding:4mm; font-family:'Consolas',monospace; font-size:9.5pt; line-height:1.7; white-space:pre-wrap; }
  .footline { margin-top:8mm; border-top:1px solid #e7ecf6; color:#8194b8; font-size:10pt; text-align:center; padding-top:3mm; }
  .toc li { padding:1.2mm 0; }
</style>
</head>
<body>

<!-- ===== الغلاف ===== -->
<div class="cover">
  <div class="cover-card">
    <div class="kicker">مشروع تعلّم آلي طبي · الشرح الشامل مع الكود</div>
    <h1>Sepsis<span class="dot">Guard</span></h1>
    <div class="sub">نظام الإنذار المبكر لإنتان الدم — وكيل سريري مبني على الأدلة</div>
    <div class="rule"></div>
    <div class="lead">
      دليل شامل يشرح المشروع كاملاً: المفاهيم الطبية، البيانات، التنظيف، هندسة الميزات، النماذج وتقييمها،
      تفسير SHAP، وكيل PubMed/OpenFDA — ثم <b>الكود الكامل لكل ملف سطراً بسطر</b> مع الشرح.
    </div>
    <div class="meta-grid">
      <div class="meta"><div class="k">البيانات</div><div class="v">2,000 مريض · 83,085 ساعة</div></div>
      <div class="meta"><div class="k">الميزات</div><div class="v">28 ميزة طبية</div></div>
      <div class="meta"><div class="k">النماذج</div><div class="v">XGBoost · LightGBM · CatBoost · LR</div></div>
      <div class="meta"><div class="k">الأداء (أفضل نموذج)</div><div class="v">AUROC 0.980 · PR-AUC 0.919</div></div>
    </div>
    <div class="foot">
      <span>B:\Projects\attendance-system\sepsis-guard</span>
      <span>Python · Optuna · SHAP · PubMed · FastAPI</span>
    </div>
  </div>
</div>

<!-- ===== الفهرس ===== -->
<section>
  <h2 class="sec"><span class="num">☰</span>الفهرس</h2>
  <ul class="tick toc">
    <li>١ · نظرة عامة ودورة عمل الوكيل</li>
    <li>٢ · معمارية المشروع والمكوّنات</li>
    <li>٣ · البيانات (Dataset)</li>
    <li>٤ · تنظيف البيانات ومعالجة النقص</li>
    <li>٥ · هندسة الميزات الطبية</li>
    <li>٦ · النماذج والتدريب والنتائج</li>
    <li>٧ · تقييم النموذج (ROC · PR · Calibration)</li>
    <li>٨ · تفسير القرار بـ SHAP</li>
    <li>٩ · وكيل الأدلة (PubMed + OpenFDA)</li>
    <li>١٠ · الواجهة والـ API</li>
    <li>١١ · معرض الرسوم البيانية (13 صورة)</li>
    <li>١٢ · <b>الكود الكامل مع الشرح التفصيلي</b> (كل ملف + خلايا الدفتر)</li>
    <li>١٣ · كيف تشغّل البرنامج</li>
    <li>١٤ · الخلاصة والملاحظة الأخلاقية</li>
  </ul>
  <div class="callout blue">ملاحظة: نصوص الشرح بخط <b>أميري</b>، والكود بمحرف أحادي المسافة
  (Monospace) للحفاظ على دقة الإزاحات في Python.</div>
</section>

<!-- ===== 1 ===== -->
<section class="newpage">
  <h2 class="sec"><span class="num">١</span>نظرة عامة ودورة عمل الوكيل</h2>
  <p><b>SepsisGuard</b> نظام كامل للكشف المبكر عن الإنتان: يأخذ العلامات الحيوية والتحاليل، فيُخرج نسبة
  خطر الإنتان، ثم يفسّر القرار بـ SHAP، ويجلب الأدلة العلمية من PubMed، ويصيغ تقريراً استشارياً موثّقاً.</p>
  <div class="callout red"><b>الفلسفة الطبية:</b> تفويت مريض مصاب أخطر بكثير من إنذار كاذب؛ لذلك نركّز على
  <b>Recall</b> و<b>PR-AUC</b> مع <b>تفسير القرار</b>.</div>
  <div class="flow">
    <div class="step"><div class="circle">١</div><div class="t">إدخال الحالة</div><div class="d">علامات + تحاليل</div></div>
    <div class="step"><div class="circle">٢</div><div class="t">النموذج</div><div class="d">نسبة الخطر</div></div>
    <div class="step"><div class="circle">٣</div><div class="t">SHAP</div><div class="d">الأسباب</div></div>
    <div class="step"><div class="circle">٤</div><div class="t">PubMed</div><div class="d">الأدلة</div></div>
    <div class="step"><div class="circle">٥</div><div class="t">التقرير</div><div class="d">موثّق</div></div>
  </div>
</section>

<!-- ===== 2 ===== -->
<section class="newpage">
  <h2 class="sec"><span class="num">٢</span>معمارية المشروع والمكوّنات</h2>
  <table>
    <thead><tr><th>المكوّن</th><th>الملف</th><th class="r">الوظيفة</th></tr></thead>
    <tbody>
      <tr><td>الدفتر الرئيسي</td><td><code>project.ipynb</code></td><td class="r">التنظيف + EDA + النماذج + Optuna + التقييم + SHAP + الوكيل</td></tr>
      <tr><td>توليد البيانات</td><td><code>ml/simulate.py</code></td><td class="r">بيانات محاكاة واقعية بنمط PhysioNet-2019</td></tr>
      <tr><td>التنظيف والهندسة</td><td><code>ml/features.py</code></td><td class="r">تعويض النقص + هندسة الميزات الطبية</td></tr>
      <tr><td>الإعدادات</td><td><code>ml/config.py</code></td><td class="r">أسماء الميزات والنطاقات الطبيعية</td></tr>
      <tr><td>مفسّر القرار</td><td><code>agent/explainer.py</code></td><td class="r">SHAP + الأسباب العربية + Force Plot</td></tr>
      <tr><td>أداة الأدلة</td><td><code>agent/pubmed.py</code></td><td class="r">PubMed E-utilities</td></tr>
      <tr><td>أداة دوائية</td><td><code>agent/openfda.py</code></td><td class="r">OpenFDA (اختياري)</td></tr>
      <tr><td>عقل الوكيل</td><td><code>agent/report.py</code></td><td class="r">دمج التحليل وبناء التقرير</td></tr>
      <tr><td>الخدمة والواجهة</td><td><code>app.py</code> · <code>templates/index.html</code></td><td class="r">FastAPI + واجهة عربية</td></tr>
    </tbody>
  </table>
</section>

<!-- ===== 3 ===== -->
<section class="newpage">
  <h2 class="sec"><span class="num">٣</span>البيانات (Dataset)</h2>
  <p>المصدر المرجعي: Kaggle (Sepsis Prediction) المستوحى من تحدي PhysioNet/CinC 2019. ولأن ملف Kaggle
  يحتاج توكن، يولّد المشروع بيانات واقعية بنفس البنية تماماً (وقابلة للاستبدال بملف Kaggle الحقيقي).</p>
  <table>
    <thead><tr><th>المجموعة</th><th class="r">الأعمدة</th></tr></thead>
    <tbody>
      <tr><td>ديموغرافيا</td><td class="r">Age · Sex</td></tr>
      <tr><td>علامات حيوية</td><td class="r">HR · O2Sat · Temp · SBP · DBP · MAP · Resp · GCS</td></tr>
      <tr><td>تحاليل</td><td class="r">WBC · Platelets · Creatinine · Lactate · Bilirubin · Glucose · BUN · pH · CRP · Hct</td></tr>
      <tr><td>مهندَسة</td><td class="r">ShockIndex · PulsePressure · SIRS · qSOFA · MAP_low · Temp_abnormal · Lactate_high · Resp_distress</td></tr>
    </tbody>
  </table>
  <div class="callout">نسبة الإنتان ≈ 18.3% من الساعات و≈ 37% من المرضى — بيانات غير متوازنة، ونقص ≈ 39%.</div>
</section>

<!-- ===== 4 ===== -->
<section class="newpage">
  <h2 class="sec"><span class="num">٤</span>تنظيف البيانات ومعالجة النقص</h2>
  <ul class="tick">
    <li><b>ترتيب وحذف التكرار</b> حسب (المريض، الساعة).</li>
    <li><b>Forward-Fill ثم Backward-Fill لكل مريض</b> (لا خلط بين المرضى).</li>
    <li><b>IterativeImputer</b> للمتبقّي (يستفيد من ارتباط الميزات).</li>
    <li><b>معالجة الشواذ بـ IQR</b> وتثبيتها (Clipping) بسياج 3×IQR.</li>
  </ul>
  <div class="callout blue">Forward-Fill لكل مريض هو المعيار الصحيح للبيانات الزمنية الطبية.</div>
</section>

<!-- ===== 5 ===== -->
<section class="newpage">
  <h2 class="sec"><span class="num">٥</span>هندسة الميزات الطبية</h2>
  <table>
    <thead><tr><th>الميزة</th><th>الصيغة</th><th class="r">الأهمية</th></tr></thead>
    <tbody>
      <tr><td>Shock Index</td><td><code>HR / SBP</code></td><td class="r">قيمة &gt; 0.9 تنبئ بالخطورة</td></tr>
      <tr><td>SIRS</td><td>حرارة · نبض · تنفس · كريات (0–4)</td><td class="r">الاستجابة الالتهابية</td></tr>
      <tr><td>qSOFA</td><td>تنفس≥22 · ضغط≤100 · وعي (0–3)</td><td class="r">إنذار سريع لخطر الوفاة</td></tr>
      <tr><td>MAP</td><td>متوسط الضغط</td><td class="r">&lt; 65 يدل على نقص تروية</td></tr>
    </tbody>
  </table>
</section>

<!-- ===== 6 ===== -->
<section class="newpage">
  <h2 class="sec"><span class="num">٦</span>النماذج والتدريب والنتائج</h2>
  <p>تقسيم حسب المريض (GroupShuffleSplit) لمنع تسريب البيانات، وأربعة نماذج مع ضبط Optuna (20 محاولة).</p>
  <table>
    <thead><tr><th>النموذج</th><th>AUROC</th><th>PR-AUC</th><th>Recall</th><th>Precision</th><th>F1</th><th>Brier</th></tr></thead>
    <tbody>
      <tr><td class="best">XGBoost ⭐</td><td>0.980</td><td>0.919</td><td>0.795</td><td class="best">0.851</td><td class="best">0.822</td><td class="best">0.044</td></tr>
      <tr><td>CatBoost</td><td class="best">0.980</td><td class="best">0.921</td><td class="best">0.956</td><td>0.670</td><td>0.788</td><td>0.062</td></tr>
      <tr><td>LightGBM</td><td>0.976</td><td>0.906</td><td>0.882</td><td>0.753</td><td>0.812</td><td>0.054</td></tr>
      <tr><td>Logistic Regression</td><td class="best">0.981</td><td class="best">0.924</td><td class="best">0.954</td><td>0.674</td><td>0.790</td><td>0.062</td></tr>
    </tbody>
  </table>
  <div class="imgbox"><img src="data:image/png;base64,@@IMG_COMPARE@@" /><div class="cap">مقارنة أداء النماذج</div></div>
</section>

<!-- ===== 7 ===== -->
<section class="newpage">
  <h2 class="sec"><span class="num">٧</span>تقييم النموذج</h2>
  <ul class="tick">
    <li><b>AUROC:</b> القدرة على الترتيب (1 مثالي).</li>
    <li><b>PR-AUC:</b> الأدق في البيانات غير المتوازنة.</li>
    <li><b>Recall:</b> من المرضى الحقيقيين كم اكتشفنا (الأهم طبياً).</li>
    <li><b>Brier/Calibration:</b> هل الاحتمال يعكس الواقع.</li>
  </ul>
  <div class="grid2">
    <div class="imgbox"><img src="data:image/png;base64,@@IMG_ROC@@" /><div class="cap">منحنيات ROC</div></div>
    <div class="imgbox"><img src="data:image/png;base64,@@IMG_CALIB@@" /><div class="cap">المعايرة + الالتباس</div></div>
  </div>
</section>

<!-- ===== 8 ===== -->
<section class="newpage">
  <h2 class="sec"><span class="num">٨</span>تفسير القرار بـ SHAP</h2>
  <p>SHAP يشرح «سبب» القرار: كم ساهم كل مؤشر في رفع/خفض الخطر — عالميّاً ومحليّاً.</p>
  <div class="imgbox"><img src="data:image/png;base64,@@IMG_SHAP@@" /><div class="cap">SHAP Summary</div></div>
  <div class="callout red"><b>حالة فعلية:</b> خطر 97% (حرِج) — الأسباب: ارتفاع CRP، انخفاض الوعي،
  ارتفاع اللاكتات، حماض، ارتفاع الكريات البيضاء.</div>
</section>

<!-- ===== 9 ===== -->
<section class="newpage">
  <h2 class="sec"><span class="num">٩</span>وكيل الأدلة (PubMed + OpenFDA)</h2>
  <p>يستخرج الوكيل المؤشرات الشاذة ويحوّلها لمصطلحات إنجليزية دقيقة، ثم يبحث في PubMed ويصيغ تقريراً موثّقاً.</p>
  <ul class="tick">
    <li>Sepsis and septic shock — Nature Reviews Disease Primers (2016).</li>
    <li>Emergency medicine updates: Management of sepsis and septic shock (2025).</li>
    <li>SIRS, SOFA, qSOFA, and NEWS in the diagnosis of sepsis (2023).</li>
  </ul>
  <div class="callout blue">PubMed وOpenFDA مجانيتان تماماً ولا تحتاجان مفتاح API.</div>
</section>

<!-- ===== 10 ===== -->
<section class="newpage">
  <h2 class="sec"><span class="num">١٠</span>الواجهة والـ API</h2>
  <table>
    <thead><tr><th>المسار</th><th>الطريقة</th><th class="r">الوظيفة</th></tr></thead>
    <tbody>
      <tr><td><code>/</code></td><td>GET</td><td class="r">الواجهة العربية</td></tr>
      <tr><td><code>/predict</code></td><td>POST</td><td class="r">تنبؤ بنموذج واحد</td></tr>
      <tr><td><code>/predict/all</code></td><td>POST</td><td class="r">تنبؤ بالنماذج الأربعة</td></tr>
      <tr><td><code>/agent/analyze</code></td><td>POST</td><td class="r">الوكيل الكامل</td></tr>
      <tr><td><code>/api/models</code></td><td>GET</td><td class="r">معلومات النماذج</td></tr>
      <tr><td><code>/health</code></td><td>GET</td><td class="r">فحص الصحة</td></tr>
    </tbody>
  </table>
</section>

<!-- ===== 11 معرض الرسوم ===== -->
<section class="newpage">
  <h2 class="sec"><span class="num">١١</span>معرض الرسوم البيانية (13 صورة)</h2>
  @@FIGURES@@
</section>

<!-- ===== 12 الكود الكامل ===== -->
<section class="newpage">
  <h2 class="sec"><span class="num">١٢</span>الكود الكامل مع الشرح التفصيلي</h2>
  <p>في هذا القسم نعرض <b>الكود الكامل لكل ملف</b> بترقيم الأسطر. كل سطر موثّق بتعليق عربي داخل الكود نفسه،
  إضافةً إلى شرح مختصر لأهم المكوّنات قبل كل ملف. نبدأ بترتيب التبعيات: الإعدادات ← البيانات ← التنظيف ←
  الوكيل ← الخدمة والواجهة ← الدفتر.</p>
</section>

@@FILES@@

<!-- ===== 13 ===== -->
<section class="newpage">
  <h2 class="sec"><span class="num">١٣</span>كيف تشغّل البرنامج؟</h2>
  <h3>تشغيل الـ API والواجهة</h3>
<pre class="shell">cd sepsis-guard
.\.venv\Scripts\python.exe app.py
# ثم افتح: http://127.0.0.1:8000
# وإن كان المنفذ مشغولاً:
.\.venv\Scripts\python.exe -m uvicorn app:app --port 8010</pre>
  <h3>فتح الدفتر</h3>
<pre class="shell">cd sepsis-guard
.\.venv\Scripts\python.exe -m jupyter lab project.ipynb</pre>
  <h3>إعادة بناء البيئة</h3>
<pre class="shell">uv venv .venv --python 3.12
uv pip install --python .venv\Scripts\python.exe -r requirements.txt</pre>
</section>

<!-- ===== 14 ===== -->
<section class="newpage">
  <h2 class="sec"><span class="num">١٤</span>الخلاصة والملاحظة الأخلاقية</h2>
  <ul class="tick">
    <li>بيانات محاكاة واقعية ببنية PhysioNet-2019.</li>
    <li>تنظيف صحيح زمنياً + هندسة ميزات طبية حقيقية.</li>
    <li>أربعة نماذج مع Optuna وتقييم شامل.</li>
    <li>تفسير SHAP + وكيل PubMed/OpenFDA + تقرير استشاري.</li>
    <li>واجهة عربية وAPI جاهزان.</li>
  </ul>
  <div class="callout red"><b>تنبيه:</b> SepsisGuard أداة دعم قرار تعليمية ولا تُغني عن التقييم الطبي السريري.</div>
  <div class="footline">بُني هذا المستند آلياً من كود المشروع الفعلي · SepsisGuard</div>
</section>

</body>
</html>
"""

# ---------------------------------------------------------------------------
# 5) تركيب الأقسام والاستبدال
# ---------------------------------------------------------------------------
files_html = ""  # أقسام الملفات
files_html += file_section("ملف الإعدادات المشتركة", "ml/config.py", INTRO_CONFIG)
files_html += file_section("ملف توليد البيانات", "ml/simulate.py", INTRO_SIMULATE)
files_html += file_section("ملف التنظيف وهندسة الميزات", "ml/features.py", INTRO_FEATURES)
files_html += file_section("ملف تفسير القرار (SHAP)", "agent/explainer.py", INTRO_EXPLAINER)
files_html += file_section("ملف أداة PubMed", "agent/pubmed.py", INTRO_PUBMED)
files_html += file_section("ملف أداة OpenFDA", "agent/openfda.py", INTRO_OPENFDA)
files_html += file_section("ملف عقل الوكيل والتقرير", "agent/report.py", INTRO_REPORT)
files_html += file_section("ملف الخدمة (API + الواجهة)", "app.py", INTRO_APP)
files_html += file_section("ملف الواجهة العربية", "templates/index.html", INTRO_TEMPLATE)

# الدفتر (خلايا الكود)
files_html += f"""
<section class="newpage">
  <h3 class="filehead">الدفتر الكامل (project.ipynb)</h3>
  <div class="path">خلايا الكود بالترتيب مع عناوينها · {code_index} خلية كود</div>
  <div class="card"><b>الهدف:</b> تنفيذ خط المشروع الكامل من البيانات إلى الوكيل، وكل خلية موثّقة بتعليقات عربية.</div>
  {nb_html}
</section>
"""

# سكربتات مساعدة
files_html += file_section("سكربت تنفيذ الدفتر", "scripts/execute_notebook.py", INTRO_EXEC)
files_html += file_section("سكربت بناء الدفتر", "scripts/build_notebook.py", INTRO_BUILD)
files_html += file_section("سكربت توليد مستند الشرح (هذا الملف)", "scripts/make_pdf.py", "<div class='card'>يقرأ الخطوط والرسوم والكود ويبني هذا المستند ثم يحوّله إلى PDF عبر Edge/Chrome headless.</div>")

html = TEMPLATE  # ابدأ من القالب
html = html.replace("@@REG@@", fonts["REG"]).replace("@@BOLD@@", fonts["BOLD"])  # الخطوط
html = html.replace("@@ITAL@@", fonts["ITAL"]).replace("@@BOLDITAL@@", fonts["BOLDITAL"])  # الخطوط المائلة
html = html.replace("@@IMG_COMPARE@@", b64(FIG / "10_model_comparison.png"))  # الصور في الأقسام
html = html.replace("@@IMG_ROC@@", b64(FIG / "07_roc_curves.png"))
html = html.replace("@@IMG_CALIB@@", b64(FIG / "09_calibration_confusion.png"))
html = html.replace("@@IMG_SHAP@@", b64(FIG / "12_shap_summary.png"))
html = html.replace("@@FIGURES@@", fig_html)  # معرض الرسوم
html = html.replace("@@FILES@@", files_html)  # أقسام الكود

out = ROOT / "docs" / "SepsisGuard-Full-Guide.html"  # مسار HTML
out.parent.mkdir(parents=True, exist_ok=True)  # تأكيد المجلد
out.write_text(html, encoding="utf-8")  # كتابة
print("HTML written:", out, f"({len(html)/1024:.0f} KB)")
print("Notebook code cells:", code_index)
