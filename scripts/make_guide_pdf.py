# =============================================================================
#  مُولّد دليل المشروع المبسّط (PDF) — يشرح المتطلبات الثمانية بلغة بسيطة جداً
#  يبني ملف HTML ثم يُحوَّل إلى PDF عبر Edge/Chrome headless.
# =============================================================================
from __future__ import annotations

import base64
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # مجلد المشروع
DOCS = ROOT / "docs"
FONTS = DOCS / "fonts"
FIG = ROOT / "figures"
IMG = DOCS / "images"


def b64(path: Path) -> str:
    """يقرأ ملفاً ويعيده بصيغة Base64 لتضمينه داخل HTML."""
    return base64.b64encode(path.read_bytes()).decode("ascii")


def fig(name: str, caption: str) -> str:
    """بطاقة صورة من مجلد الرسوم مع تعليق."""
    p = FIG / name
    if not p.exists():
        return ""
    return ('<figure class="fig"><img src="data:image/png;base64,%s" alt="%s"/>'
            '<figcaption>%s</figcaption></figure>' % (b64(p), caption, caption))


def photo(name: str, caption: str) -> str:
    """بطاقة صورة فوتوغرافية (صور المتطلبات)."""
    p = IMG / name
    if not p.exists():
        return ""
    return ('<figure class="shot"><img src="data:image/jpeg;base64,%s" alt="%s"/>'
            '<figcaption>%s</figcaption></figure>' % (b64(p), caption, caption))


FONT_REG = b64(FONTS / "Amiri-Regular.ttf")
FONT_BOLD = b64(FONTS / "Amiri-Bold.ttf")
FONT_ITAL = b64(FONTS / "Amiri-Italic.ttf")

# -----------------------------------------------------------------------------
#  الأنماط (CSS) — تصميم فخم بأسلوب طبي
# -----------------------------------------------------------------------------
CSS = """
@font-face{font-family:'Amiri';src:url(data:font/ttf;base64,@@FREG@@) format('truetype');font-weight:400;font-style:normal}
@font-face{font-family:'Amiri';src:url(data:font/ttf;base64,@@FBOLD@@) format('truetype');font-weight:700;font-style:normal}
@font-face{font-family:'Amiri';src:url(data:font/ttf;base64,@@FITAL@@) format('truetype');font-weight:400;font-style:italic}
@page{size:A4;margin:14mm 13mm}
*{box-sizing:border-box;-webkit-print-color-adjust:exact;print-color-adjust:exact}
html,body{margin:0;padding:0}
body{font-family:'Amiri',serif;color:#1b2438;font-size:12.6pt;line-height:1.95;direction:rtl}
h1,h2,h3,h4{font-family:'Amiri',serif;line-height:1.45;margin:0}
p{margin:0 0 8px;text-align:justify}
ul,ol{margin:6px 0 10px;padding-right:22px}
li{margin-bottom:5px}
code{font-family:Consolas,'Courier New',monospace;background:#eef4fb;border:1px solid #d6e2f0;
     border-radius:5px;padding:0 5px;font-size:10.5pt;direction:ltr;display:inline-block}
pre{font-family:Consolas,'Courier New',monospace;background:#0f1a2e;color:#dbe7ff;border-radius:10px;
    padding:11px 13px;font-size:9.6pt;line-height:1.65;direction:ltr;text-align:left;overflow:hidden;
    white-space:pre-wrap;border:1px solid #24365a}
pre .cm{color:#7d94b8}
.gold{color:#b8912f}
.muted{color:#6b7791}
.center{text-align:center}

/* ===== الغلاف ===== */
.cover{page-break-after:always}
.cover-card{position:relative;border-radius:20px;overflow:hidden;color:#eef4ff;
  background:radial-gradient(900px 520px at 85% -10%,#1c3a63 0%,#0b1220 62%),#0b1220;
  padding:30mm 18mm 16mm;min-height:252mm;border:1px solid #24365a}
.cover-card:before{content:"";position:absolute;inset:14px;border:1px solid rgba(184,145,47,.55);
  border-radius:14px;pointer-events:none}
.cover .kicker{color:#9fb6d8;letter-spacing:.5px;font-size:12pt}
.cover h1{font-size:40pt;margin:10px 0 4px;background:linear-gradient(90deg,#fff,#8fc9ff);
  -webkit-background-clip:text;background-clip:text;color:transparent}
.cover .sub{font-size:16pt;color:#cfe0f7;margin-bottom:6px}
.cover .divider{height:3px;width:130px;background:linear-gradient(90deg,#b8912f,transparent);margin:14px 0 18px}
.cover .lead{font-size:13.5pt;color:#c8d8ef;max-width:150mm}
.cover .meta{margin-top:20px;display:grid;grid-template-columns:1fr 1fr;gap:9px}
.cover .meta div{background:rgba(255,255,255,.05);border:1px solid #24365a;border-radius:10px;padding:9px 12px}
.cover .meta b{display:block;color:#8fc9ff;font-size:11pt}
.cover .meta span{font-size:11pt;color:#dbe7ff}
.cover .foot{margin-top:22px;color:#93a7c6;font-size:11pt}

/* ===== الأقسام ===== */
section{page-break-before:always}
section.first{page-break-before:auto}
.sec-head{display:flex;align-items:center;gap:12px;margin:0 0 6px}
.sec-num{width:36px;height:36px;border-radius:50%;background:linear-gradient(135deg,#2563eb,#38bdf8);
  color:#fff;font-weight:700;display:flex;align-items:center;justify-content:center;font-size:14pt;flex:none}
h2.sec-title{font-size:20pt;color:#0f2a5c}
.sec-line{height:2px;background:linear-gradient(90deg,#2563eb,#b8912f,transparent);margin:4px 0 14px}
h3{font-size:15pt;color:#123a72;margin:16px 0 6px}
h4{font-size:13pt;color:#1b2438;margin:12px 0 4px}

/* ===== صناديق ===== */
.box{border-radius:12px;padding:12px 15px;margin:10px 0;border:1px solid #d6e2f0;background:#f7fafd}
.box .tag{display:inline-block;font-weight:700;font-size:11pt;padding:2px 10px;border-radius:999px;margin-bottom:6px}
.b-ask{border-color:#c9b06a;background:#fdf8ec}
.b-ask .tag{background:#b8912f;color:#fff}
.b-kid{border-color:#8fd0b0;background:#f0fbf5}
.b-kid .tag{background:#2e9e6b;color:#fff}
.b-do{border-color:#9dc4ea;background:#f1f7fe}
.b-do .tag{background:#2563eb;color:#fff}
.b-say{border-color:#e0b4a8;background:#fdf2ef}
.b-say .tag{background:#c0503a;color:#fff}
.b-warn{border-color:#e6c15a;background:#fffbea}
.b-warn .tag{background:#c99a06;color:#fff}
.b-ev{border-color:#cfd8e6;background:#fafbfd}

table{width:100%;border-collapse:collapse;margin:10px 0;font-size:11.4pt}
th,td{border:1px solid #d6e2f0;padding:7px 9px;text-align:right;vertical-align:middle}
th{background:#eaf2fb;color:#123a72;font-weight:700}
tbody tr:nth-child(even){background:#f8fbfe}
td.num{text-align:center;font-variant-numeric:tabular-nums}

.fig{margin:12px 0;text-align:center;page-break-inside:avoid}
.fig img{width:100%;max-height:120mm;object-fit:contain;border:1px solid #d6e2f0;border-radius:10px;background:#fff}
.fig figcaption{font-size:10.6pt;color:#6b7791;margin-top:5px}
.shots{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:12px 0}
.shot{margin:0;text-align:center;page-break-inside:avoid}
.shot img{width:100%;max-height:108mm;object-fit:contain;border:1px solid #d6e2f0;border-radius:10px;background:#fff}
.shot figcaption{font-size:10.6pt;color:#6b7791;margin-top:5px}

.steps{counter-reset:st;margin:10px 0}
.step{position:relative;padding:10px 46px 10px 12px;border:1px solid #d6e2f0;border-radius:11px;
  background:#fbfdff;margin-bottom:8px;page-break-inside:avoid}
.step:before{counter-increment:st;content:counter(st);position:absolute;right:12px;top:10px;
  width:26px;height:26px;border-radius:50%;background:#2563eb;color:#fff;font-weight:700;
  display:flex;align-items:center;justify-content:center;font-size:11.5pt}
.step b{color:#0f2a5c}

.grid2{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.card{border:1px solid #d6e2f0;border-radius:12px;padding:11px 13px;background:#fbfdff;page-break-inside:avoid}
.card b{display:block;color:#0f2a5c;font-size:12.4pt;margin-bottom:3px}
.card .ex{color:#2e9e6b;font-size:11pt}
.card .muted{font-size:11pt}

.check{list-style:none;padding:0}
.check li{border:1px solid #cfe6d8;background:#f2fbf6;border-radius:10px;padding:8px 12px;margin-bottom:6px}
.check li:before{content:"✔ ";color:#2e9e6b;font-weight:700}
.check li.no{border-color:#f0d3cc;background:#fdf4f1}
.check li.no:before{content:"✖ ";color:#c0503a}
"""


# -----------------------------------------------------------------------------
#  محتوى المستند
# -----------------------------------------------------------------------------
def cover() -> str:
    return """
<div class="cover"><div class="cover-card">
  <div class="kicker">مشروع تعلّم آلي طبي — دليل مبسّط</div>
  <h1>SepsisGuard</h1>
  <div class="sub">نظام الإنذار المبكر لإنتان الدم</div>
  <div class="divider"></div>
  <div class="lead">
    هذا الدليل يشرح <b>المشروع كله من الألف إلى الياء</b> بلغة بسيطة جدًا —
    كما لو أنني أشرح لطفل لم يسمع بهذه الكلمات من قبل.
    ويركّز أولًا على <b>المتطلبات الثمانية</b> التي وردت في صور شاشة الدكتور،
    ويبيّن لكل مطلوب: <b>ما هو؟ وماذا فعلنا فيه بالضبط؟ وأين نجده في المشروع؟</b>
  </div>
  <div class="meta">
    <div><b>الفكرة</b><span>كشف الإنتان مبكرًا قبل أن يفوت الوقت</span></div>
    <div><b>البيانات</b><span>83,085 ساعة قياس · 2,000 مريض · 28 ميزة</span></div>
    <div><b>الخوارزميات</b><span>XGBoost · LightGBM · CatBoost · Logistic</span></div>
    <div><b>الأفضل</b><span>XGBoost — F1 = 0.82 · AUROC = 0.98</span></div>
    <div><b>الأدوات</b><span>Optuna · SHAP · PubMed · OpenFDA</span></div>
    <div><b>الواجهة</b><span>FastAPI + موقع عربي كامل بحسابات وسجل مرضى</span></div>
  </div>
  <div class="foot">📄 اقرأ الدليل بالترتيب — كل قسم يبني على الذي قبله.</div>
</div></div>
"""


def sec_requirements() -> str:
    return """
<section class="first">
  <div class="sec-head"><div class="sec-num">1</div><h2 class="sec-title">المتطلبات كما وصلتنا (صور الشاشة)</h2></div>
  <div class="sec-line"></div>
  <p>هاتان صورتان التُقطتا من شاشة الدكتور. الأولى تعرض المتطلبات من ١ إلى ٦، والثانية تكمل من ٤ إلى ٨.
     لنقرأهما معًا، ثم نفصّل كل مطلوب على حدة في الأقسام القادمة.</p>

  <div class="shots">
    @@SHOT1@@
    @@SHOT2@@
  </div>

  <div class="box b-ask">
    <span class="tag">نص المتطلبات كاملًا</span>
    <ol>
      <li><b>تحميل أي بيانات Dataset من Kaggle.</b></li>
      <li><b>تنظيف البيانات وتحويلها لـ Dataset للمودل.</b></li>
      <li><b>تدريب مودل بما لا يقل عن ٣ خوارزميات واختيار أفضل نتيجة.</b></li>
      <li><b>تحسين الـ Hyperparameters.</b></li>
      <li><b>بناء وكيل كأداة لوكيل الذكاء الاصطناعي.</b></li>
      <li><b>جعل المودل كأداة.</b></li>
      <li><b>ربط خدمة API واحدة على الأقل كأداة.</b></li>
      <li><b>يجب أن يكون للمودل فكرة ومعنى ويحل مشكلة.</b></li>
    </ol>
  </div>

  <h3>🧭 خريطة سريعة: كل مطلوب ← أين نُفّذ؟</h3>
  <table>
    <thead><tr><th style="width:34px">#</th><th>المطلوب</th><th>أين نُفّذ في المشروع</th><th style="width:70px">الحالة</th></tr></thead>
    <tbody>
      <tr><td class="num">1</td><td>بيانات من Kaggle</td><td><code>project.ipynb</code> قسم 1 + <code>ml/simulate.py</code></td><td class="num">✔</td></tr>
      <tr><td class="num">2</td><td>تنظيف البيانات وتحويلها</td><td><code>ml/features.py</code> + <code>project.ipynb</code> أقسام 3–4</td><td class="num">✔</td></tr>
      <tr><td class="num">3</td><td>٣ خوارزميات على الأقل</td><td><code>project.ipynb</code> أقسام 6–8 (٤ خوارزميات)</td><td class="num">✔</td></tr>
      <tr><td class="num">4</td><td>تحسين Hyperparameters</td><td><code>project.ipynb</code> قسم 7 (Optuna)</td><td class="num">✔</td></tr>
      <tr><td class="num">5</td><td>وكيل كأداة</td><td><code>agent/report.py</code> + <code>app.py</code> مسار <code>/agent/analyze</code></td><td class="num">✔</td></tr>
      <tr><td class="num">6</td><td>جعل المودل كأداة</td><td><code>app.py</code> مسارات <code>/predict</code> و <code>/predict/all</code></td><td class="num">✔</td></tr>
      <tr><td class="num">7</td><td>ربط خدمة API خارجية</td><td><code>agent/pubmed.py</code> (PubMed) + <code>agent/openfda.py</code></td><td class="num">✔</td></tr>
      <tr><td class="num">8</td><td>فكرة ومعنى وتحل مشكلة</td><td>كشف الإنتان مبكرًا — القسم 2 من هذا الدليل</td><td class="num">✔</td></tr>
    </tbody>
  </table>
</section>
"""


def sec_story() -> str:
    return """
<section>
  <div class="sec-head"><div class="sec-num">2</div><h2 class="sec-title">الحكاية كلها في صفحة واحدة</h2></div>
  <div class="sec-line"></div>

  <div class="box b-kid">
    <span class="tag">تخيّل معي</span>
    <p>تخيّل أنك دخلت مستشفى، وفي غرفة العناية المركزة مريض مربوط بأجهزة. كل ساعة يمرّ عليها
    <b>ممرض</b> ويسجّل الأرقام في ورقة: النبض، الحرارة، الضغط، الأكسجين، ونتائج التحاليل.</p>
    <p>هذه الأرقام تبدو عادية في البداية… لكن هناك مرض خطير اسمه <b>الإنتان (Sepsis)</b>:
    هو أن يتفاعل جسم المريض مع عدوى بشكل عنيف جدًا، فيبدأ يهاجم نفسه. المشكلة أنه
    <b>يتسلل بصمت</b> — الأرقام تتغيّر ببطء شديد، فالعين البشرية قد لا تلاحظ الخطر إلا متأخرًا.</p>
    <p><b>والوقت هنا يساوي حياة.</b> كل ساعة تأخير في إعطاء المضاد الحيوي ترفع احتمال الوفاة.</p>
    <p>فكرة المشروع بجملة واحدة: <b>نجعل الحاسوب يقرأ تلك الأرقام كلها في نفس اللحظة، ويتعلّم من
    آلاف الحالات السابقة، ثم يقول لنا: «انتبهوا، هذا المريض خطر الإنتان عنده 97%… وهذه الأسباب».</b></p>
  </div>

  <h3>🎯 لماذا هذا المشروع مهم؟</h3>
  <div class="grid2">
    <div class="card"><b>الخطر صامت</b><span class="muted">الأرقام تتغيّر ببطء، والبشر ينشغلون بمئات المهام.</span></div>
    <div class="card"><b>الوقت حاسم</b><span class="muted">التأخير ساعة واحدة يرفع الوفيات بشكل ملموس.</span></div>
    <div class="card"><b>الحاسوب لا يتعب</b><span class="muted">يقرأ 28 مؤشرًا في لحظة، ويعطي نفس الدقة في الساعة الثالثة صباحًا.</span></div>
    <div class="card"><b>لكن… يجب أن يفهم</b><span class="muted">الطبيب لن يثق برقم غامض؛ لذلك نشرح «لماذا» عبر SHAP.</span></div>
  </div>

  <h3>🔄 كيف يعمل النظام؟ خمس خطوات فقط</h3>
  <div class="steps">
    <div class="step"><b>المريض يُقاس:</b> ندخل ٢٠ رقمًا (العمر، النبض، الحرارة، اللاكتات، CRP…).</div>
    <div class="step"><b>المودل يحسب:</b> نُخرج رقمًا واحدًا بين 0 و 1 = احتمال الإنتان.</div>
    <div class="step"><b>SHAP يفسّر:</b> يقول لنا أي مؤشر رفع الخطر وأي مؤشر خفّضه وبكم.</div>
    <div class="step"><b>PubMed يجلب الأدلة:</b> يبحث تلقائيًا في مكتبة الأبحاث الطبية عن أوراق حديثة.</div>
    <div class="step"><b>التقرير يُصاغ:</b> تقرير عربي كامل بالأسباب والتوصيات والمراجع — قابل للطباعة PDF.</div>
  </div>

  <div class="box b-say">
    <span class="tag">💬 جملة تقولها للدكتور</span>
    «المشروع يقرأ ٢٨ مؤشرًا سريريًا لكل ساعة، ويتنبأ بالإنتان قبل أن يظهر سريريًا، ثم يشرح الأسباب
    ويجلب الأدلة العلمية — والهدف الأساسي <b>عدم تفويت أي مريض</b> حتى لو زادت الإنذارات الكاذبة قليلًا.»
  </div>
</section>
"""


def req(n: int, title: str, ask: str, kid: str, do: str, evidence: str, say: str) -> str:
    """يبني قسم مطلوب واحد."""
    return """
<section>
  <div class="sec-head"><div class="sec-num">%(n)s</div><h2 class="sec-title">المطلوب %(n)s — %(title)s</h2></div>
  <div class="sec-line"></div>
  <div class="box b-ask"><span class="tag">📌 نص المطلوب (من صورة الشاشة)</span><p>%(ask)s</p></div>
  <div class="box b-kid"><span class="tag">الشرح</span>%(kid)s</div>
  <div class="box b-do"><span class="tag">✅ ماذا فعلنا بالضبط</span>%(do)s</div>
  %(evidence)s
  <div class="box b-say"><span class="tag">💬 قل هذا للدكتور</span><p>%(say)s</p></div>
</section>
""" % dict(n=n, title=title, ask=ask, kid=kid, do=do, evidence=evidence, say=say)


def sec_glossary() -> str:
    items = [
        ("Dataset — البيانات", "جدول ضخم جدًا. تخيّل دفتر مدرسة فيه صف لكل ساعة قياس، وعمود لكل مؤشر طبي.",
         "عندنا: 83,085 صف × 28 عمودًا."),
        ("Model — المودل", "طالب اجتهد وحفظ آلاف الأمثلة، فصار يستطيع التوقّع في حالة جديدة لم يرها.",
         "عندنا: ملف محفوظ في مجلد models/."),
        ("Algorithm — الخوارزمية", "طريقة المذاكرة. طالب يرتّب المعلومات على شكل شجرة، وآخر يرسم خطًا مستقيمًا.",
         "عندنا ٤ طرق: XGBoost، LightGBM، CatBoost، Logistic."),
        ("Hyperparameters — الإعدادات المسبقة", "مفاتيح تضبط قبل المذاكرة: كم ساعة أدرس؟ كم صفحة أراجع في الجلسة؟ لا يعرفها المودل من نفسه.",
         "عندنا: Optuna جرّب ٢٠ تركيبة لكل مودل واختار الأفضل."),
        ("Feature Engineering — هندسة الميزات", "أن تصنع معلومة جديدة مفيدة من معلومات موجودة. مثال: النبض ÷ الضغط = مؤشر الصدمة.",
         "عندنا: ٨ مؤشرات طبية محسوبة (Shock Index، SIRS، qSOFA…)."),
        ("Imputation — تعويض النقائص", "إذا نسي أحدهم تسجيل الحرارة اليوم، نقدّرها من آخر قيمة معروفة لنفس المريض.",
         "عندنا: Forward-Fill لكل مريض ثم IterativeImputer."),
        ("Data Leakage — تسرّب البيانات", "أن يرى الطالب أسئلة الاختبار قبل الاختبار فيبدو عبقريًا وهو ليس كذلك!",
         "عندنا: قسّمنا حسب المريض لا حسب السطر — مرضى الاختبار مختلفون تمامًا."),
        ("AUROC", "لو رتّبنا المرضى من الأخطر للأقل، كم احتمالية أن يأتي المريض المصاب فوق السليم؟ 1 = ممتاز، 0.5 = عشوائي.",
         "عندنا: 0.98 — قريب جدًا من الممتاز."),
        ("PR-AUC", "المقياس الأدق عندما تكون الحالات المصابة قليلة (غير متوازنة).",
         "عندنا: 0.92."),
        ("Recall — الاستدعاء", "من المرضى الحقيقيين، كم واحدًا اكتشفناه؟ هو الأهم طبيًا: تفويت مريض كارثة.",
         "عندنا: 0.80 لأفضل مودل، و0.95 لخوارزميتين."),
        ("Precision — الدقة", "من الذين أنذرنا عليهم، كم كانوا مرضى فعلًا؟ أي كم إنذارًا كاذبًا أطلقنا.",
         "عندنا: 0.85 لأفضل مودل."),
        ("Calibration — المعايرة", "هل الرقم صادق؟ إذا قال 90% فأرجو أن يكون فعلًا نحو 90 من كل 100 مريض مرضى.",
         "عندنا: منحنى معايرة + مقياس Brier منخفض (0.044)."),
        ("SHAP", "مُحقّق يحقّق في قرار المودل: يقول أي مؤشر رفع الخطر (أحمر) وأي خفّضه (أزرق) وبأي مقدار.",
         "عندنا: Summary + Bar + Force Plot."),
        ("Agent — الوكيل", "مساعد ذكي ينفّذ خطوات بالترتيب: يحسب، يفسّر، يبحث، ثم يكتب تقريرًا.",
         "عندنا: agent/report.py يدمج كل شيء."),
        ("API", "باب رسمي يتكلم به برنامجان مع بعضهما. نطرق الباب برسالة فنستلم ردًا منظّمًا.",
         "عندنا: PubMed E-utilities + OpenFDA + مسارات FastAPI."),
    ]
    cards = "".join(
        '<div class="card"><b>%s</b><span class="muted">%s</span><br><span class="ex">↳ %s</span></div>' % t
        for t in items
    )
    return """
<section>
  <div class="sec-head"><div class="sec-num">11</div><h2 class="sec-title">قاموس المصطلحات — كل كلمة بجملة واحدة</h2></div>
  <div class="sec-line"></div>
  <p>كل كلمة غريبة مرّت في الدليل، مشروحة هنا بتشبيه من الحياة اليومية.</p>
  <div class="grid2">%s</div>
</section>
""" % cards


def sec_journey() -> str:
    steps = [
        ("نجمع البيانات", "نقرأ جدول القياسات (سطر لكل ساعة قياس). كل صف = لحظة واحدة من حياة مريض."),
        ("ننظّف ونرتّب", "نرتّب حسب (المريض، الساعة) — لأن تعويض النقص يحتاج ترتيبًا زمنيًا."),
        ("نعالج النقص", "Forward-Fill ثم Backward-Fill لكل مريض على حدة، ثم IterativeImputer للمتبقّي."),
        ("نضبط الشواذ", "نستخدم سياج 3×IQR — نُقرّب القيم الشاذة دون حذف الصف (كي لا نخسر ساعات مهمة)."),
        ("نصنع مؤشرات طبية", "Shock Index = النبض ÷ الضغط · SIRS (0-4) · qSOFA (0-3) · MAP · ضغط النبض."),
        ("نقسّم البيانات", "80% تدريب / 20% اختبار، وبمرضى مختلفين (GroupShuffleSplit) لمنع التسرّب."),
        ("ندرّب ٤ خوارزميات", "Logistic كخط أساس + XGBoost + LightGBM + CatBoost داخل Pipeline واحد."),
        ("نحسّن الإعدادات", "Optuna (طريقة TPE) بـ ٢٠ محاولة لكل مودل، والهدف تعظيم PR-AUC."),
        ("نقيس ونقارن", "AUROC · PR-AUC · Recall · Precision · F1 · Accuracy · Brier + منحنيات ROC/PR/Calibration."),
        ("نشرح القرار", "SHAP يعطينا أسباب كل قرار بالعربية، ورسم Force Plot لكل حالة."),
        ("نبني الوكيل", "النموذج + SHAP + PubMed + OpenFDA → تقرير عربي موثّق بالمراجع."),
        ("نصنع الموقع", "FastAPI + واجهة عربية كاملة: حسابات، سجل مرضى، طابور فرز، تصدير PDF/CSV."),
    ]
    body = "".join('<div class="step">%s</div>' % s for s in
                   ("<b>%s:</b> %s" % (t, d) for t, d in steps))
    return """
<section>
  <div class="sec-head"><div class="sec-num">12</div><h2 class="sec-title">رحلة المشروع خطوة بخطوة</h2></div>
  <div class="sec-line"></div>
  <p>هذه هي الرحلة الكاملة من الجدول الخام إلى تقرير طبي جاهز للطباعة.</p>
  <div class="steps">%s</div>
</section>
""" % body


def sec_ui() -> str:
    return """
<section>
  <div class="sec-head"><div class="sec-num">13</div><h2 class="sec-title">جولة في الموقع — كل شاشة وماذا تفعل</h2></div>
  <div class="sec-line"></div>
  <table>
    <thead><tr><th>الشاشة</th><th>الرابط</th><th>ماذا تفعل؟</th></tr></thead>
    <tbody>
      <tr><td>إعداد المدير</td><td><code>/setup</code></td><td>تُفتح مرة واحدة أول تشغيل لإنشاء حساب مدير النظام (لا توجد كلمات مرور افتراضية).</td></tr>
      <tr><td>تسجيل الدخول</td><td><code>/login</code></td><td>دخول الطاقم، ومنها رابط تسجيل مريض جديد.</td></tr>
      <tr><td>تسجيل مريض</td><td><code>/register</code></td><td>المريض ينشئ حسابه فيُنشأ له ملف طبي مرتبط به.</td></tr>
      <tr><td>لوحة المعلومات</td><td><code>/</code></td><td>إحصاءات + طابور الفرز + أحدث التحليلات.</td></tr>
      <tr><td>سجل المرضى</td><td><code>/patients</code></td><td>بحث وعرض كل الملفات وآخر نتيجة خطر لكل مريض.</td></tr>
      <tr><td>ملف المريض</td><td><code>/patients/{id}</code></td><td>مخطط تطوّر الخطر عبر الزمن + سجل كل التحليلات.</td></tr>
      <tr><td>تحليل حالة</td><td><code>/patients/{id}/analyze</code></td><td>إدخال القياسات وتشغيل الوكيل وحفظ النتيجة تلقائيًا.</td></tr>
      <tr><td>تقرير الحالة</td><td><code>/cases/{id}</code></td><td>النتيجة + أسباب SHAP + الملاحظات + الأدلة + التقرير.</td></tr>
      <tr><td>طباعة PDF</td><td><code>/cases/{id}/print</code></td><td>نسخة أنيقة للطباعة أو الحفظ كـ PDF.</td></tr>
      <tr><td>طابور الفرز</td><td><code>/triage</code></td><td>الحالات مرتّبة من الأخطر إلى الأقل لمتابعة الأولويات.</td></tr>
      <tr><td>إدارة المستخدمين</td><td><code>/admin/users</code></td><td>إنشاء وتعديل وحذف الحسابات، صفحة مخصّصة لكل دور.</td></tr>
      <tr><td>سجل التدقيق</td><td><code>/admin/audit</code></td><td>من فعل ماذا ومتى، مع حذف عملية أو تحديد الكل وحذف.</td></tr>
      <tr><td>التحليل السريع</td><td><code>/quick</code></td><td>تجربة فورية بلا حفظ + جدول مقارنة النماذج الأربعة.</td></tr>
    </tbody>
  </table>
  <div class="box b-warn"><span class="tag">🔐 ملاحظة أمنية</span>
    كلمات المرور مخزّنة بـ PBKDF2 (200 ألف تكرار + ملح لكل مستخدم)، والجلسة كوكي موقّع HMAC.
    كل الصفحات والـ API تتطلب تسجيل دخول (عدا الدخول والتسجيل وفحص الصحة).</div>
</section>
"""


def sec_run() -> str:
    return """
<section>
  <div class="sec-head"><div class="sec-num">14</div><h2 class="sec-title">كيف تشغّل المشروع؟ (نسخ ولصق)</h2></div>
  <div class="sec-line"></div>

  <h3>أ) تشغيل الموقع والـ API</h3>
  <pre>cd B:\\Projects\\attendance-system\\sepsis-guard
.\\.venv\\Scripts\\python.exe app.py
<span class="cm"># ثم افتح:  http://127.0.0.1:8000        (الواجهة)
# وتوثيق الـ API:  http://127.0.0.1:8000/docs</span></pre>

  <h3>ب) فتح الـ Notebook (التدريب الكامل)</h3>
  <pre>.\\.venv\\Scripts\\python.exe -m jupyter lab project.ipynb</pre>

  <h3>ج) إعادة بناء البيئة من الصفر</h3>
  <pre>uv venv .venv --python 3.12
uv pip install --python .venv\\Scripts\\python.exe -r requirements.txt</pre>

  <h3>د) إعادة توليد ملفات PDF (الدليلان)</h3>
  <pre><span class="cm"># دليل الكود الكامل</span>
.\\.venv\\Scripts\\python.exe scripts\\make_pdf.py
<span class="cm"># دليل المتطلبات المبسّط (هذا الملف)</span>
.\\.venv\\Scripts\\python.exe scripts\\make_guide_pdf.py</pre>

  <div class="box b-warn"><span class="tag">⚠️ تنبيه</span>
    إن كان المنفذ 8000 مشغولًا، شغّل على منفذ آخر:
    <code>python -m uvicorn app:app --port 8010</code></div>
</section>
"""


def sec_files() -> str:
    return """
<section>
  <div class="sec-head"><div class="sec-num">15</div><h2 class="sec-title">خريطة الملفات — أين تجد كل شيء؟</h2></div>
  <div class="sec-line"></div>
  <pre>sepsis-guard/
├── project.ipynb              ← الـ Notebook الكامل (تنظيف + EDA + 4 نماذج + Optuna + SHAP)
├── app.py                     ← تشغيل الموقع + مسارات الـ API
├── service.py                 ← طبقة الخدمة: تحميل النماذج + التنبؤ + تشغيل الوكيل
├── web/                       ← واجهة النظام
│   ├── store.py               ← قاعدة البيانات SQLite (مستخدمون/مرضى/حالات/تدقيق)
│   ├── security.py            ← تشفير كلمات المرور + توقيع الجلسة
│   ├── deps.py                ← الصلاحيات (مدير/طبيب/ممرض/مريض)
│   ├── routes.py              ← كل صفحات الموقع
│   └── charts.py              ← رسوم SVG (تطوّر الخطر، توزيع الخطورة)
├── templates/                 ← القوالب العربية RTL (13 قالبًا)
├── static/css/app.css         ← التصميم + التفاعلات الدقيقة
├── static/js/app.js           ← السمة + الإشعارات + الأنيميشن
├── ml/
│   ├── config.py              ← أسماء الميزات العربية + النطاقات الطبيعية
│   ├── simulate.py            ← مولّد بيانات بنمط PhysioNet-2019
│   └── features.py            ← التنظيف + تعويض النقص + هندسة الميزات
├── agent/
│   ├── explainer.py           ← تفسير SHAP بالعربية + Force Plot
│   ├── pubmed.py              ← أداة PubMed E-utilities
│   ├── openfda.py             ← أداة OpenFDA
│   └── report.py              ← عقل الوكيل: يدمج كل شيء ويصيغ التقرير
├── models/                    ← النماذج المحفوظة + metadata.json
├── figures/                   ← 13 صورة PNG للرسوم البيانية
├── data/
│   ├── raw/sepsis_raw.csv     ← البيانات الخام
│   ├── sepsis_clean.csv       ← البيانات بعد التنظيف والهندسة
│   └── app.db                 ← قاعدة بيانات الموقع (تُنشأ تلقائيًا)
├── docs/                      ← دليل PDF الشامل + هذا الدليل + خط أميري
├── scripts/                   ← سكربتات بناء الـ Notebook وتوليد الـ PDF
└── requirements.txt           ← المكتبات المطلوبة</pre>
</section>
"""


def sec_qa() -> str:
    qa = [
        ("لماذا استخدمتم بيانات محاكاة بدل تحميلها من Kaggle مباشرة؟",
         "ملف Kaggle يحتاج حسابًا وتوكن تنزيل. لذلك بنينا مولّدًا ينتج نفس البنية الطبية تمامًا "
         "(ساعات، نقص، عدم توازن، حالات مُلبِسة)، والكود يقرأ ملف Kaggle الحقيقي بنفس الأعمدة دون تغيير أي سطر آخر."),
        ("لماذا نعوّض النقص لكل مريض على حدة وليس للجدول كامل؟",
         "لأن القيم تُسجَّل زمنيًا؛ آخر قياس لنفس المريض هو أفضل تقدير لقيمته الحالية. خلط قيم مريض بآخر خطأ طبي."),
        ("لماذا قسّمتم حسب المريض لا حسب السطر؟",
         "ساعات نفس المريض متشابهة جدًا؛ لو وُزّعت على التدريب والاختبار لبالغ النموذج في أدائه (تسرّب بيانات)."),
        ("ما فائدة Optuna؟",
         "ضبط آلي أذكى من التجربة اليدوية: ٢٠ محاولة لكل مودل، والهدف تعظيم PR-AUC المناسب للبيانات غير المتوازنة."),
        ("لماذا Recall أهم من Accuracy؟",
         "لأن تفويت مريض (False Negative) أخطر بكثير من إنذار كاذب. Accuracy تخدع في البيانات غير المتوازنة."),
        ("ما فائدة SHAP؟",
         "يجعل القرار مفهومًا: يحدّد لكل حالة أي مؤشر رفع الخطر وأي مؤشر خفّضه وبأي مقدار — وهذا أساس ثقة الطبيب."),
        ("كيف يعمل PubMed E-utilities؟",
         "خطوتان: esearch يجلب المعرّفات (PMID) بكلمات مفتاحية مستخرجة من المؤشرات الشاذة، ثم efetch يجلب التفاصيل "
         "(العنوان، المجلة، السنة) ونربطها بالحالة."),
        ("هل نحتاج مفتاح API مدفوعًا؟",
         "لا. PubMed و OpenFDA مجانيتان تمامًا ولا تحتاجان مفتاحًا."),
        ("لماذا Logistic Regression منافس قوي؟",
         "لأن الإشارة الطبية (SIRS، اللاكتات، مؤشر الصدمة) شبه خطية، فيقدّم Recall و PR-AUC ممتازين — "
         "لكن اخترنا XGBoost لأنه أفضل توازنًا وأقل إنذارات كاذبة."),
        ("أين «الوكيل» بالضبط في المشروع؟",
         "في <code>agent/report.py</code>: دالة <code>analyze_case</code> تنفّذ خمس خطوات بالترتيب "
         "(تنبؤ ← SHAP ← PubMed ← OpenFDA ← تقرير)، ويستدعيها مسار <code>/agent/analyze</code>."),
    ]
    rows = "".join(
        '<div class="step"><b>%s</b><br>%s</div>' % (q, a) for q, a in qa
    )
    return """
<section>
  <div class="sec-head"><div class="sec-num">16</div><h2 class="sec-title">أسئلة الدكتور المتوقعة — وأجوبة قصيرة</h2></div>
  <div class="sec-line"></div>
  <div class="steps">%s</div>
</section>
""" % rows


def sec_checklist() -> str:
    return """
<section>
  <div class="sec-head"><div class="sec-num">17</div><h2 class="sec-title">قائمة التحقق النهائية</h2></div>
  <div class="sec-line"></div>
  <ul class="check">
    <li>تحميل/تجهيز Dataset — الكود يقرأ ملف Kaggle الحقيقي إن وُجد، وإلا يولّد بيانات بنفس البنية.</li>
    <li>تنظيف البيانات وتحويلها لبيانات صالحة للمودل — ترتيب + تعويض نقص لكل مريض + ضبط شواذ.</li>
    <li>هندسة ميزات طبية حقيقية — ٨ مؤشرات سريرية معتمدة.</li>
    <li>٤ خوارزميات (المطلوب ٣) — Logistic + XGBoost + LightGBM + CatBoost.</li>
    <li>اختيار أفضل نتيجة — XGBoost حسب F1 مع أفضل Precision ومعايرة.</li>
    <li>تحسين Hyperparameters — Optuna (TPE) ٢٠ محاولة لكل مودل.</li>
    <li>مقاييس تقييم كاملة — AUROC · PR-AUC · Recall · Precision · F1 · Accuracy · Brier + منحنيات.</li>
    <li>تفسير القرار — SHAP (Summary + Bar + Force Plot) بالعربية.</li>
    <li>جعل المودل كأداة — <code>/predict</code> و <code>/predict/all</code>.</li>
    <li>بناء وكيل كأداة — <code>/agent/analyze</code> يشغّل الوكيل الكامل.</li>
    <li>ربط خدمة API خارجية — PubMed E-utilities (+ OpenFDA).</li>
    <li>فكرة ومعنى يحل مشكلة — كشف الإنتان مبكرًا لدعم قرار الطبيب.</li>
    <li>واجهة عربية كاملة — حسابات، سجل مرضى، طفور فرز، تصدير PDF/CSV، سجل تدقيق.</li>
  </ul>
  <div class="box b-warn"><span class="tag">⚕️ ملاحظة أخلاقية</span>
    هذا النظام <b>أداة دعم قرار تعليمية</b> ولا يُغني عن التقييم الطبي السريري.</div>
  <div class="box b-say"><span class="tag">🎓 جملة الختام</span>
    «المشروع يمشي في رحلة كاملة: بيانات ← تنظيف ← مؤشرات ← ٤ خوارزميات ← تحسين ← تقييم ← تفسير ←
    وكيل بأدوات خارجية ← واجهة تُستخدم فعليًا وتُنتج تقريرًا موثّقًا.»</div>
</section>
"""


def build_html() -> str:
    body = (
        cover()
        + sec_requirements()
        + sec_story()
        + req(
            3, "تحميل بيانات Dataset من Kaggle",
            "«تحميل أي بيانات Dataset من Kaggle.»",
            """<p>تخيّل أنك تريد أن تتعلّم كيف تميّز التفاح الجيد من الفاسد. لن تستطيع أن تتعلّم
            إلا إذا رأيت <b>آلاف التفاحات</b> ووُضع بجانب كل واحدة ورقة تقول: جيد أو فاسد.
            هذه الورقة تسمّى «الإجابة الصحيحة»، ومجموعة الأمثلة تسمّى <b>Dataset (بيانات)</b>.</p>
            <p>Kaggle هو <b>سوق كبير للبيانات</b> — موقع فيه آلاف الجداول الجاهزة. الدكتور طلب
            أن نجلب جدولًا من هناك.</p>
            <p><b>لكن هناك مشكلة صغيرة:</b> تحميل ملف من Kaggle يحتاج حسابًا شخصيًا و«مفتاح توكن» —
            وهذا لا يمكن تشغيله تلقائيًا على أي جهاز. فماذا فعلنا؟ بنينا <b>مصنعًا صغيرًا يصنع
            بيانات بنفس الشكل تمامًا</b>، وفي نفس الوقت جعلنا الكود <b>يقرأ ملف Kaggle الحقيقي
            إن وُجد</b> دون تغيير أي سطر آخر.</p>""",
            """<p>الملف <code>ml/simulate.py</code> يولّد بيانات تحاكي بدقة مجموعة
            <b>PhysioNet/CinC Challenge 2019</b> (نفس تحدّي Kaggle):</p>
            <ul>
              <li><b>2,000 مريض</b> × <b>83,085 ساعة قياس</b> × <b>28 ميزة</b>.</li>
              <li>نسبة الإنتان ≈ <b>18.3%</b> من الساعات، و≈ <b>37%</b> من المرضى — بيانات غير متوازنة كالواقع.</li>
              <li>≈ <b>39%</b> قيم مفقودة (التحاليل تُقاس متقطّعًا) — تمامًا كالحقيقة.</li>
              <li><b>25%</b> من غير المصابين لديهم التهاب/SIRS بدون إنتان — حالات مُلبِسة تجعل النموذج واقعيًا.</li>
            </ul>
            <p>وفي الـ Notebook القسم 1 يقرأ الملف الحقيقي أولًا إن كان موجودًا:</p>
            <pre>RAW_FILE = RAW_DIR / "sepsis_raw.csv"          <span class="cm"># مسار البيانات الخام</span>
if not RAW_FILE.exists():                       <span class="cm"># إن لم يوجد ملف Kaggle الحقيقي</span>
    df_raw = generate_raw(...)                  <span class="cm"># نولّد بيانات بنفس البنية</span></pre>
            <p>أي أن استبدال البيانات الحقيقية = <b>نسخ ملف واحد فقط</b> باسم
            <code>data/raw/sepsis_raw.csv</code> بنفس الأعمدة.</p>""",
            fig("01_target_distribution.png",
                "توزيع الهدف: كم ساعة فيها إنتان وكم ساعة سليمة — لاحظ عدم التوازن (18%)") +
            fig("02_missing_before_after.png",
                "نسبة القيم المفقودة قبل المعالجة وبعدها — 39% ثم تنخفض إلى صفر"),
            """«نستخدم نفس بنية بيانات PhysioNet-2019 المستخدمة في تحدّي Kaggle، مع مولّد يحفظ
            نفس الخصائص الطبية (ساعات، نقص، عدم توازن، حالات مُلبِسة). والكود يقبل ملف Kaggle
            الحقيقي بنفس الأعمدة دون أي تعديل.»"""
        )
        + req(
            4, "تنظيف البيانات وتحويلها",
            "«تنظيف البيانات وتحويلها لـ Dataset للمودل.»",
            """<p>البيانات الخام تشبه <b>دفترًا مكتوبًا بخط سريع</b>: فيه فراغات، وفيه أرقام مكتوبة
            بالخطأ (حرارة 300 درجة!)، وفيه صفوف مكرّرة. لو أعطيت هذا الدفتر للمودل مباشرة
            فسيُخطئ، لأن المودل يفهم الأرقام فقط ولا يفهم «فراغ».</p>
            <p>التنظيف يعني: <b>نرتّب الدفتر، نملأ الفراغات بذكاء، ونضبط الأرقام الشاذة</b> —
            كل ذلك <b>دون حذف صفوف</b>، لأن كل صف قد يكون فيه لحظة مهمة من حياة المريض.</p>
            <p>تشبيه آخر: لو كان عندك خط ساعة مقطوعًا في فيلم، لن تحذف الفيلم — بل تصلح الفيديو.</p>""",
            """<p>كل هذا في <code>ml/features.py</code> بأربع خطوات مرتّبة:</p>
            <ol>
              <li><b>الترتيب وحذف التكرار</b> حسب (المريض، الساعة) — شرط أساسي للتعويض الزمني.</li>
              <li><b>Forward-Fill ثم Backward-Fill لكل مريض على حدة:</b> آخر قيمة معروفة تُنقل للأمام،
                  والقيمة التالية تُنقل للخلف. ولا يجوز أبدًا خلط قيم مريض بقيم مريض آخر.</li>
              <li><b>IterativeImputer للمتبقّي:</b> انحدار تكراري يستفيد من ارتباط الميزات
                  (مثلًا الكرياتينين و BUN مرتبطان) فيقدّر قيمة أدق من رقم ثابت.</li>
              <li><b>ضبط الشواذ بـ IQR</b> مع سياج 3×IQR (Clipping) — نُقرّب ولا نحذف، حتى لا نطمس
                  إشارات مهمة مثل ارتفاع اللاكتات.</li>
            </ol>
            <p>وبعد ذلك <b>هندسة الميزات</b>: نبني ٨ مؤشرات سريرية معتمدة من الأرقام الخام.</p>""",
            fig("03_vitals_by_label.png",
                "النبض ومتوسط الضغط واللاكتات: الفرق واضح بين المرضى وغير المرضى") +
            fig("06_sirs_qsofa.png",
                "درجات SIRS و qSOFA — مؤشرات سريرية معتمدة نقلناها للمودل") +
            fig("04_correlation_heatmap.png",
                "مصفوفة الارتباط: تكشف العلاقات بين الميزات وبعضها"),
            """«الترتيب زمنيًا لكل مريض، ثم تعويض النقص على ثلاث مراحل (Forward/Backward ثم
            IterativeImputer)، ثم ضبط الشواذ بـ IQR بالتقريب لا بالحذف — حتى لا نفقد الساعات
            الحرجة قرب تدهور المريض.»"""
        )
        + req(
            5, "تدريب ٣ خوارزميات على الأقل واختيار الأفضل",
            "«تدريب مودل بما لا يقل عن ٣ خوارزميات واختيار أفضل نتيجة.»",
            """<p>تخيّل أنك تريد أن تنجح في اختبار. هناك طرق مختلفة للمذاكرة: واحد يرسم خرائط ذهنية،
            وآخر يحلّ تمارين كثيرة، وثالث يلخّص. <b>الخوارزمية = طريقة المذاكرة.</b></p>
            <p>لا نعرف مسبقًا أي طريقة ستنجح أكثر مع هذا الجدول، فنجرّب أكثر من واحدة ثم
            <b>نقارن نتائجهم على بيانات لم يروها من قبل</b> ونختار الأفضل.</p>
            <p>طلب الدكتور <b>٣ على الأقل</b> — ونحن درّبنا <b>٤</b>! وواحد منها «خط أساس» بسيط
            لنقيس كم تحسّننا فعليًا.</p>""",
            """<p>في <code>project.ipynb</code> الأقسام 6–8 ندرّب أربع خوارزميات داخل
            <b>Pipeline</b> واحد (المعالجة + النموذج معًا حتى لا تتسرّب البيانات):</p>
            <table>
              <thead><tr><th>الخوارزمية</th><th>فكرتها بجملة</th><th>AUROC</th><th>PR-AUC</th><th>Recall</th><th>Precision</th><th>F1</th></tr></thead>
              <tbody>
                <tr><td><b>XGBoost</b> ⭐ الأفضل</td><td>أشجار قرار متتابعة، كل شجرة تُصلح خطأ التي قبلها</td><td class="num">0.980</td><td class="num">0.919</td><td class="num">0.795</td><td class="num">0.851</td><td class="num">0.822</td></tr>
                <tr><td>CatBoost</td><td>نفس الفكرة مع معالجة ذكية للفئات</td><td class="num">0.980</td><td class="num">0.921</td><td class="num">0.956</td><td class="num">0.670</td><td class="num">0.788</td></tr>
                <tr><td>LightGBM</td><td>أشجار سريعة جدًا وخفيفة</td><td class="num">0.976</td><td class="num">0.906</td><td class="num">0.882</td><td class="num">0.753</td><td class="num">0.812</td></tr>
                <tr><td>Logistic (خط أساس)</td><td>يرسم خطًا مستقيمًا يفصل بين الحالتين</td><td class="num">0.981</td><td class="num">0.924</td><td class="num">0.954</td><td class="num">0.674</td><td class="num">0.790</td></tr>
              </tbody>
            </table>
            <p><b>كيف اخترنا الأفضل؟</b> حسب <b>F1</b> (يوازن الدقة والاستدعاء) ← فاز <b>XGBoost</b>،
            وهو أيضًا الأعلى في Precision وأفضل معايرة (أقل Brier = 0.044).</p>
            <p><b>التقسيم:</b> 80% تدريب / 20% اختبار باستخدام <code>GroupShuffleSplit</code>
            <b>حسب المريض</b> — أي أن مرضى الاختبار مختلفون تمامًا عن مرضى التدريب (منع التسرّب).</p>""",
            fig("10_model_comparison.png",
                "مقارنة الخوارزميات الأربع على بيانات اختبار مستقلة") +
            fig("07_roc_curves.png", "منحنيات ROC — كلما اقترب المنحنى من الزاوية العليا كان أفضل") +
            fig("08_pr_curves.png", "منحنيات Precision-Recall — الأدق في البيانات غير المتوازنة") +
            fig("09_calibration_confusion.png",
                "المعايرة + مصفوفة الالتباس: هل الاحتمال المُخرج يعكس الواقع فعلًا؟"),
            """«درّبنا ٤ خوارزميات داخل Pipeline واحد بعد تقسيم حسب المريض لمنع التسرّب،
            واخترنا XGBoost حسب F1 لأنه أفضل توازنًا وأقل إنذارات كاذبة. ولاحظ أن Logistic
            منافس قوي (Recall 0.95) لأن الإشارة الطبية شبه خطية — نقطة ناضجة للتحليل.»"""
        )
        + req(
            6, "تحسين الـ Hyperparameters",
            "«تحسين الـ Hyperparameters.»",
            """<p>قبل أن تذاكر، هناك قرارات تأخذها <b>أنت</b> وليس الكتاب: كم ساعة أدرس في الجلسة؟
            كم استراحة؟ هل أبدأ بالصعب أم السهل؟ هذه القرارات تسمّى <b>Hyperparameters</b>:
            <b>إعدادات نضبطها قبل التدريب ولا يتعلّمها المودل من نفسه</b>.</p>
            <p>لو جرّبتها بيدك، ستحتاج أيامًا: ٢٠ إعدادًا × عشرات القيم. لذلك نستخدم
            <b>روبوتًا يجرّب بذكاء</b> ويتعلّم من كل تجربة أي الاتجاهات أفضل.</p>""",
            """<p>في <code>project.ipynb</code> القسم 7 نستخدم <b>Optuna</b> بخوارزمية
            <b>TPE</b> (تخمين ذكي مبني على التجارب السابقة):</p>
            <ul>
              <li><b>20 محاولة</b> لكل مودل من الثلاثة (XGBoost، LightGBM، CatBoost).</li>
              <li>الهدف المُحسَّن: <b>تعظيم PR-AUC</b> — لأنه المقياس الأنسب للبيانات غير المتوازنة.</li>
              <li>كل محاولة تُقيَّم بـ <b>تحقّق متقاطع</b> داخل بيانات التدريب فقط (لا يرى الاختبار أبدًا).</li>
            </ul>
            <p>ثم نأخذ أفضل الإعدادات وندرّب المودل النهائي عليها، ونحفظه في <code>models/</code>
            مع كل مقاييسه في <code>metadata.json</code>.</p>
            <p><b>لماذا لا نجرّب كل الاحتمالات؟</b> لأن العدد ينفجر (ملايين التركيبات)؛
            TPE يصل لنتيجة ممتازة بعدد تجارب قليل جدًا.</p>""",
            """<div class="box b-ev"><span class="tag">📎 مثال من الكود</span>
            <pre>N_TRIALS = 20                                  <span class="cm"># عدد محاولات Optuna لكل مودل</span>
study = optuna.create_study(direction="maximize")  <span class="cm"># نريد أعلى PR-AUC</span>
study.optimize(objective, n_trials=N_TRIALS)   <span class="cm"># البحث الذكي</span></pre></div>""",
            """«استخدمنا Optuna بخوارزمية TPE وبعدد ٢٠ محاولة لكل مودل، والهدف تعظيم PR-AUC
            مع تحقّق متقاطع داخل التدريب فقط — وهذا يمنع الإفراط في التخصيص (Overfitting).»"""
        )
        + req(
            7, "بناء وكيل كأداة لوكيل الذكاء الاصطناعي",
            "«بناء وكيل كأداة لوكيل الذكاء الاصطناعي.» + «جعل المودل كأداة.»",
            """<p>كلمة <b>Agent (وكيل)</b> تعني: <b>مساعد ينفّذ مهمة كاملة بخطوات مرتّبة</b>، لا خطوة واحدة.</p>
            <p>تخيّل أنك طلبت من مساعد: «جهّز لي تقريرًا عن هذا المريض». المساعد لا يعطيك رقمًا فقط،
            بل: <b>يحسب الخطر ← يفحص الأسباب ← يبحث عن أبحاث ← يكتب التقرير</b>.</p>
            <p>و«<b>أداة</b>» تعني أن هذا المساعد نفسه <b>يمكن لوكيل ذكاء اصطناعي آخر أن يستدعيه</b>
            كما نستدعي نحن آلة حاسبة: نعطيه مدخلات فيعطينا مخرجات منظّمة.</p>
            <p>ولذلك: <b>المودل صار أداة</b> (يعطيك احتمالًا)، و<b>الوكيل صار أداة</b> (يعطيك تقريرًا كاملًا).</p>""",
            """<p>الوكيل موجود في <code>agent/report.py</code> — دالة واحدة اسمها
            <code>analyze_case</code> تنفّذ خمس خطوات بالترتيب:</p>
            <div class="steps">
              <div class="step"><b>النموذج:</b> يُخرج احتمال الإنتان (مثال: 97% خطر حرِج).</div>
              <div class="step"><b>SHAP:</b> يحدّد الأسباب بدقة («ارتفاع CRP + انخفاض الوعي + ارتفاع اللاكتات»).</div>
              <div class="step"><b>PubMed:</b> يبحث تلقائيًا بكلمات مفتاحية مستخرجة من المؤشرات الشاذة.</div>
              <div class="step"><b>OpenFDA (اختياري):</b> يجلب معلومات مضاد حيوي شائع.</div>
              <div class="step"><b>التقرير:</b> يُصاغ بالعربية موثّقًا بروابط PubMed الرسمية.</div>
            </div>
            <p>وفي <code>app.py</code> صار هذا الوكيل متاحًا كأداة عبر مسار واحد:</p>
            <pre>POST /agent/analyze     <span class="cm"># ← يرسل القياسات، فيستلم التقرير الكامل بصيغة JSON</span></pre>
            <p>والواجهة نفسها تستدعي هذا المسار بزر واحد: «🚀 تشغيل الوكيل».</p>""",
            fig("12_shap_summary.png",
                "SHAP Summary: كل مؤشر وأثره على القرار — الأسباب بلغة مفهومة") +
            fig("14_shap_force_high_risk.png",
                "Force Plot لحالة خطر عالٍ: العوامل التي دفعت القرار نحو «إنتان»"),
            """«الوكيل في agent/report.py ينفّذ خمس خطوات بالترتيب: تنبؤ ← SHAP ← PubMed ←
            OpenFDA ← تقرير. وهو متاح كأداة واحدة عبر POST /agent/analyze، ويمكن لأي وكيل
            ذكاء اصطناعي آخر استدعاءه بنفس الطريقة.»"""
        )
        + req(
            8, "ربط خدمة API واحدة على الأقل كأداة",
            "«ربط خدمة API واحدة على الأقل كأداة.»",
            """<p><b>API</b> تعني: <b>باب رسمي يتكلم به برنامجان مع بعضهما</b>.</p>
            <p>تخيّل أنك تريد أن تسأل مكتبة ضخمة عن كتاب. لا تدخل وتفتّش بنفسك، بل تذهب إلى
            <b>شبّاك الاستعلامات</b> وتقول: «أريد كتبًا عن الإنتان» فيأتيك librarian بالنتائج.</p>
            <p>PubMed هو أكبر مكتبة أبحاث طبية في العالم، وله شبّاك اسمه <b>E-utilities</b> —
            مجاني تمامًا ولا يحتاج مفتاحًا. فربطناه كأداة داخل الوكيل.</p>""",
            """<p>ربطنا <b>خدمتين</b> (المطلوب واحدة):</p>
            <table>
              <thead><tr><th>الخدمة</th><th>الملف</th><th>ماذا تجلب؟</th></tr></thead>
              <tbody>
                <tr><td><b>PubMed E-utilities</b></td><td><code>agent/pubmed.py</code></td>
                    <td>أحدث الأوراق العلمية المحكّمة المرتبطة بحالة المريض</td></tr>
                <tr><td><b>OpenFDA</b></td><td><code>agent/openfda.py</code></td>
                    <td>معلومات مضاد حيوي شائع: دواعي الاستعمال، التحذيرات، التفاعلات</td></tr>
              </tbody>
            </table>
            <p><b>كيف يعمل PubMed بالتفصيل؟</b> خطوتان:</p>
            <ol>
              <li><code>esearch</code> — نرسل كلمات مفتاحية مشتقّة من المؤشرات الشاذة
                  (مثل <code>hypotension</code>، <code>hyperlactatemia</code>، <code>thrombocytopenia</code>)
                  فيعيد لنا قائمة المعرّفات (PMID).</li>
              <li><code>efetch</code> — نرسل المعرّفات فيعيد لنا التفاصيل: العنوان، المجلة، السنة، المؤلفون.</li>
            </ol>
            <p>ثم نربط كل ورقة بحالة المريض برابط رسمي قابل للنقر.</p>
            <pre>query = pubmed.build_query(findings["abnormal_features"])  <span class="cm"># بناء الاستعلام</span>
references = pubmed.search_pubmed(query, retmax=5)          <span class="cm"># جلب 5 أوراق</span></pre>""",
            """<div class="box b-ev"><span class="tag">📎 مثال استجابة حقيقية (مختصرة)</span>
            <pre>{
  "probability": 0.9701,
  "risk_level": "حرِج جداً",
  "best_model": "xgboost",
  "reasons": ["البروتين التفاعلي CRP = 180 mg/L (مرتفع) — يرفع الخطر", "..."],
  "references": [{"title": "Sepsis and septic shock.",
                  "journal": "...", "url": "https://pubmed.ncbi.nlm.nih.gov/28117397/"}],
  "report": "# 🧬 تقرير SepsisGuard الاستشاري ..."
}</pre></div>""",
            """«ربطنا خدمتين خارجيتين: PubMed E-utilities لجلب الأوراق المحكّمة، و OpenFDA
            لمعلومات المضادات الحيوية — وكلتاهما مجانية ولا تحتاج مفتاح API، وتُستدعى
            تلقائيًا داخل الوكيل من كلمات مفتاحية مشتقة من المؤشرات الشاذة.»"""
        )
        + req(
            9, "الفكرة والمعنى — أن يحلّ المشروع مشكلة حقيقية",
            "«يجب أن يكون للمودل فكرة ومعنى ويحل مشكلة.»",
            """<p>هذا المطلوب هو <b>الأهم</b>، لأنه يسأل: لماذا نبني كل هذا؟</p>
            <p>تخيّل أن صديقك في المستشفى، وكل ساعة تمرّ وأنت لا تعرف هل حالته تتحسّن أم تسوء.
            <b>الإنتان يقتل مريضًا كل بضع ثوانٍ في العالم</b> إذا لم يُكتشف مبكرًا، وكل ساعة
            تأخير في المضاد الحيوي ترفع الوفيات.</p>
            <p>مشكلتنا الحقيقية إذن: <b>كيف نُنبّه الطبيب قبل أن يتدهور المريض؟</b>
            هذا هو «المعنى» — ليس تمرينًا على جدول بيانات، بل أداة تخدم قرارًا طبيًا.</p>
            <p>ولهذا اخترنا التركيز على <b>Recall</b> (عدم تفويت مريض) بدلًا من Accuracy،
            وعلى <b>تفسير القرار</b> حتى يثق الطبيب، وعلى <b>الأدلة العلمية</b> حتى يكون
            القرار موثّقًا.</p>""",
            """<p>المشروع يقدّم قيمة واضحة في أربع نقاط:</p>
            <div class="grid2">
              <div class="card"><b>كشف مبكر</b><span class="muted">قبل ظهور الأعراض سريريًا — الوقت هو الفرق.</span></div>
              <div class="card"><b>قرار مفهوم</b><span class="muted">SHAP يشرح «لماذا» لكل مريض على حدة.</span></div>
              <div class="card"><b>موثّق علميًا</b><span class="muted">كل تقرير مربوط بأوراق PubMed حديثة.</span></div>
              <div class="card"><b>قابل للاستخدام فعلًا</b><span class="muted">موقع كامل بحسابات وسجل مرضى وتصدير PDF/CSV.</span></div>
            </div>
            <p>ولم نقف عند حدّ «نموذج في Notebook»: بنينا <b>نظامًا كاملًا</b> يستطيع ممرض
            أن يستخدمه في الطوارئ، ويحفظ كل حالة في ملف المريض، ويرتّب الحالات بالخطر في
            <b>طابور فرز</b>، ويطبع تقريرًا جاهزًا للتوقيع.</p>""",
            """<div class="box b-ev"><span class="tag">📎 من الفكرة إلى الأثر</span>
            <table>
              <thead><tr><th>المشكلة</th><th>حلّنا</th></tr></thead>
              <tbody>
                <tr><td>الأرقام كثيرة والوقت قليل</td><td>نموذج يقرأ ٢٨ مؤشرًا في لحظة</td></tr>
                <tr><td>الخطر يظهر متأخرًا</td><td>تنبؤ مبكر مع قياس كل ساعة</td></tr>
                <tr><td>الطبيب لا يثق بصندوق أسود</td><td>تفسير SHAP بالعربية لكل حالة</td></tr>
                <tr><td>القرار يحتاج مرجعًا</td><td>PubMed + OpenFDA داخل التقرير</td></tr>
                <tr><td>الحالات تُنسى بين الورديات</td><td>سجل مرضى + طابور فرز + سجل تدقيق</td></tr>
              </tbody>
            </table></div>""",
            """«المشكلة حقيقية: الإنتان يقتل إن لم يُكتشف مبكرًا، وكل ساعة تأخير ترفع الوفيات.
            لذلك ركّزنا على Recall (عدم تفويت مريض) وعلى تفسير القرار بـ SHAP وعلى الأدلة
            العلمية — والنظام كامل وقابل للاستخدام، لا مجرد نموذج في دفتر.»"""
        )
        + sec_glossary()
        + sec_journey()
        + sec_ui()
        + sec_run()
        + sec_files()
        + sec_qa()
        + sec_checklist()
    )
    html = (
        '<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8"/>'
        '<title>SepsisGuard — دليل المتطلبات المبسّط</title><style>' + CSS + '</style></head><body>'
        + body + '</body></html>'
    )
    html = html.replace("@@FREG@@", FONT_REG).replace("@@FBOLD@@", FONT_BOLD).replace("@@FITAL@@", FONT_ITAL)
    html = html.replace("@@SHOT1@@", photo(
        "WhatsApp Image 2026-12-31 at 8.10.44 AM.jpeg",
        "الصورة ١: المتطلبات من ١ إلى ٦ على شاشة الدكتور"))
    html = html.replace("@@SHOT2@@", photo(
        "WhatsApp Imagee 2026-12-31 at 8.10.44 AM.jpeg",
        "الصورة ٢: تكملة المتطلبات من ٤ إلى ٨"))
    return html


if __name__ == "__main__":
    out = DOCS / "SepsisGuard-Requirements-Guide.html"
    out.write_text(build_html(), encoding="utf-8")
    print("HTML written:", out, round(out.stat().st_size / 1024), "KB")
