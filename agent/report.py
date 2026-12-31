# =============================================================================
#  مشروع SepsisGuard — نظام الإنذار المبكر لإنتان الدم
#  الملف: agent/report.py
#  الوظيفة: عقل الوكيل — يدمج كل الأدوات معاً لإنتاج تحليل استشاري موثّق:
#           1) تشغيل النموذج على العلامات الحيوية -> نسبة الخطر.
#           2) تفسير SHAP -> أسباب الخطر بلغة طبية.
#           3) البحث في PubMed -> أحدث الأوراق العلمية المرتبطة بالحالة.
#           4) (اختياري) OpenFDA -> معلومات المضادات الحيوية.
#           5) صياغة تقرير طبي عربي موثّق بالمراجع.
# =============================================================================

from __future__ import annotations  # لتوقيعات أنواع حديثة

import pandas as pd  # لتجهيز صف بيانات المريض

from ml.config import MODEL_FEATURES, NORMAL_RANGES  # ترتيب الميزات والنطاقات الطبيعية
from ml.features import add_clinical_features  # هندسة الميزات عند التنبؤ

from . import openfda  # أداة OpenFDA الاختيارية
from . import pubmed  # أداة PubMed
from .explainer import describe_feature, explain_row  # تفسير SHAP

# مستويات الخطورة بالعربية حسب عتبات الاحتمال
RISK_LEVELS = [
    (0.20, "منخفض", "#2ecc71"),   # خطر منخفض
    (0.50, "متوسط", "#f1c40f"),   # خطر متوسط
    (0.80, "مرتفع", "#e67e22"),   # خطر مرتفع
    (1.01, "حرِج جداً", "#e74c3c"),  # خطر حرِج (إسعافي)
]

# المؤشرات التي نستخدمها لتوليد استعلام PubMed (مربوطة بمصطلحات إنجليزية)
QUERY_FEATURES = ["HR", "SBP", "MAP", "Resp", "Temp", "O2Sat", "WBC", "Lactate",  # القائمة
                  "Platelets", "Creatinine", "GCS", "qSOFA"]  # نهاية القائمة


def risk_level(probability: float) -> tuple[str, str]:
    """يحوّل احتمال الخطر إلى (وصف عربي، لون) لعرضه في الواجهة."""
    for threshold, label, color in RISK_LEVELS:  # المرور على المستويات
        if probability < threshold:  # أول مستوى يحقق الشرط
            return label, color  # أعده
    return RISK_LEVELS[-1][1], RISK_LEVELS[-1][2]  # الحالة القصوى


def clinical_findings(row: pd.Series) -> dict:
    """يستخرج الملاحظات السريرية المهمة (qSOFA، SIRS، مؤشر الصدمة، المؤشرات الشاذة)."""
    abnormal = []  # المؤشرات غير الطبيعية
    for feature in QUERY_FEATURES:  # المرور على المؤشرات المهمة
        if feature not in row:  # غير موجودة
            continue  # تخطَّ
        value = float(row[feature])  # القيمة
        if feature == "qSOFA":  # درجة qSOFA
            if value >= 2:  # عتبة الخطورة
                abnormal.append(feature)  # أضفها
            continue  # انتقل
        low, high = NORMAL_RANGES.get(feature, (None, None))  # النطاق الطبيعي
        if low is not None and (value > high or value < low):  # خارج النطاق
            abnormal.append(feature)  # أضفها للمؤشرات الشاذة

    # أسطر عربية موجزة تصف الحالة
    lines = [  # قائمة الملاحظات
        f"درجة qSOFA = {int(row['qSOFA'])} من 3 (تنفس، ضغط، وعي)",  # qSOFA
        f"درجة SIRS = {int(row['SIRS'])} من 4 (حرارة، نبض، تنفس، كريات)",  # SIRS
        f"مؤشر الصدمة = {float(row['ShockIndex']):.2f} (الطبيعي 0.5-0.9)",  # مؤشر الصدمة
        f"متوسط الضغط الشرياني = {float(row['MAP']):.0f} mmHg (الطبيعي ≥ 65)",  # متوسط الضغط
        f"اللاكتات = {float(row['Lactate']):.1f} mmol/L (الطبيعي < 2)",  # اللاكتات
    ]
    return {  # إرجاع الملاحظات
        "qsofa": int(row["qSOFA"]),  # qSOFA
        "sirs": int(row["SIRS"]),  # SIRS
        "shock_index": round(float(row["ShockIndex"]), 2),  # مؤشر الصدمة
        "map": round(float(row["MAP"]), 1),  # متوسط الضغط
        "lactate": round(float(row["Lactate"]), 2),  # اللاكتات
        "abnormal_features": abnormal,  # المؤشرات الشاذة
        "lines": lines,  # الأسطر العربية
    }


def rule_based_guidance(probability: float, findings: dict, row: pd.Series) -> list[str]:
    """توصيات إرشادية مبنية على إرشادات Surviving Sepsis Campaign (للاسترشاد لا للوصف)."""
    tips = []  # قائمة التوصيات
    if probability >= 0.5:  # خطر مرتفع
        tips.append("⚠️ خطر مرتفع: يُنصح بإبلاغ الطبيب المناوب فوراً وتفعيل مسار الإنتان (Sepsis Pathway).")
    if findings["qsofa"] >= 2:  # qSOFA مرتفع
        tips.append("⚠️ qSOFA ≥ 2: خطر مضاعفات عالٍ؛ راقب العلامات الحيوية كل 15-30 دقيقة.")
    if float(row["MAP"]) < 65 or float(row["SBP"]) < 90:  # انخفاض الضغط
        tips.append("💧 انخفاض ضغط الدم (MAP<65 أو SBP<90): ابدأ سوائل بلورية 30 مل/كغ وقيّم الحاجة للمقويات الوعائية.")
    if float(row["Lactate"]) >= 4:  # لاكتات عالٍ جداً
        tips.append("🧪 لاكتات ≥ 4 mmol/L: مؤشر نقص تروية شديد؛ أعد القياس خلال ساعتين وأبدأ الإنعاش الفوري.")
    elif float(row["Lactate"]) >= 2:  # لاكتات مرتفع
        tips.append("🧪 ارتفاع اللاكتات (≥ 2): أعد القياس ضمن 2-4 ساعات لمتابعة الاستجابة للإنعاش.")
    # حزمة الساعات الأولى الثلاث وفق SSC
    tips.append("💊 حزمة الإنتان (SSC): قياس اللاكتات، سحب مزارع الدم قبل المضاد الحيوي، وبدء مضاد حيوي واسع الطيف خلال ساعة.")
    tips.append("🩺 البحث عن مصدر العدوى وضبطه (Source control) خلال أقرب وقت عملي.")
    tips.append("ℹ️ ملاحظة: هذا النظام أداة دعم قرار ولا يُغني عن التقييم الطبي السريري الكامل.")
    return tips  # إرجاع التوصيات


def build_report(patient: dict, probability: float, findings: dict, reasons: list[str],
                 guidance: list[str], references: list[dict]) -> str:
    """يصيغ التقرير الاستشاري النهائي بالعربية على شكل نص Markdown موثّق."""
    level, _ = risk_level(probability)  # مستوى الخطورة
    lines = [  # بداية التقرير
        "# 🧬 تقرير SepsisGuard الاستشاري",  # العنوان
        "",
        f"**تقدير خطر الإنتان: {probability * 100:.1f}% — مستوى: {level}**",  # النسبة والمستوى
        "",
        "## 1) ملخّص العلامات الحيوية",  # قسم العلامات
    ]
    for key, value in patient.items():  # المرور على مدخلات المريض
        label = describe_feature(key, float(value)) if isinstance(value, (int, float)) else f"{key} = {value}"  # وصف
        lines.append(f"- {label}")  # سطر لكل مؤشر
    lines += ["", "## 2) الملاحظات السريرية"]  # قسم الملاحظات
    lines += [f"- {line}" for line in findings["lines"]]  # الأسطر
    lines += ["", "## 3) " + ("العوامل المخفّضة للخطر (SHAP)" if probability < 0.5 else "الأسباب الرئيسية (SHAP)")]  # قسم الأسباب
    lines += [f"- {r}" for r in reasons]  # الأسباب
    lines += ["", "## 4) التوصيات الإرشادية"]  # قسم التوصيات
    lines += [f"- {g}" for g in guidance]  # التوصيات
    lines += ["", "## 5) الأدلة العلمية (PubMed)"]  # قسم المراجع
    if references:  # إن وُجدت مراجع
        for ref in references:  # المرور عليها
            if ref.get("error"):  # خطأ في جلبها
                lines.append(f"- {ref['error']}")  # اذكر الخطأ
                continue  # تابع
            authors = ", ".join(ref.get("authors", []))  # المؤلفون
            lines.append(  # سطر مرجع
                f"- **{ref.get('title', '')}** — {ref.get('journal', '')} ({ref.get('year', '')})"
                + (f" · {authors}" if authors else "")
                + f" · [PubMed]({ref.get('url', '')})"
            )
    else:  # لا مراجع
        lines.append("- لم يتم العثور على مراجع (تحقّق من الاتصال بالإنترنت).")  # ملاحظة
    lines += ["", "---", "_تم إنشاء هذا التقرير آلياً بواسطة وكيل SepsisGuard لأغراض تعليمية._"]  # خاتمة
    return "\n".join(lines)  # دمج الأسطر


def analyze_case(pipeline, patient: dict, top_k: int = 8, use_pubmed: bool = True,
                 use_openfda: bool = False) -> dict:
    """يشغّل الوكيل الكامل لحالة مريض واحدة ويعيد كل النتائج (يستخدمه app.py)."""
    raw_df = pd.DataFrame([patient])  # صف واحد من المدخلات
    engineered = add_clinical_features(raw_df)  # هندسة الميزات السريرية
    x = engineered[MODEL_FEATURES]  # الميزات النهائية بترتيب التدريب

    probability = float(pipeline.predict_proba(x)[0, 1])  # احتمال الإنتان
    prediction = int(probability >= 0.5)  # القرار الثنائي
    level, color = risk_level(probability)  # وصف/لون الخطورة

    explanation = explain_row(pipeline, x, top_k=top_k, probability=probability)  # تفسير SHAP
    findings = clinical_findings(engineered.iloc[0])  # الملاحظات السريرية
    guidance = rule_based_guidance(probability, findings, engineered.iloc[0])  # التوصيات

    references: list[dict] = []  # المراجع
    if use_pubmed:  # إن طُلب البحث العلمي
        query = pubmed.build_query(findings["abnormal_features"])  # بناء الاستعلام
        references = pubmed.search_pubmed(query, retmax=5)  # البحث

    drug_info = None  # معلومات الدواء الاختيارية
    if use_openfda:  # إن طُلب OpenFDA
        drug_info = openfda.drug_label_info("ceftriaxone")  # مثال على مضاد حيوي شائع

    report = build_report(patient, probability, findings, explanation["reasons"], guidance, references)  # التقرير

    return {  # تجميع مخرجات الوكيل
        "probability": round(probability, 4),  # الاحتمال
        "prediction": prediction,  # 0/1
        "risk_level": level,  # وصف الخطورة
        "risk_color": color,  # لون الخطورة
        "findings": findings,  # الملاحظات السريرية
        "explanation": explanation,  # تفسير SHAP
        "reasons": explanation["reasons"],  # الأسباب
        "guidance": guidance,  # التوصيات
        "references": references,  # المراجع العلمية
        "pubmed_query": pubmed.build_query(findings["abnormal_features"]) if use_pubmed else None,  # الاستعلام
        "drug_info": drug_info,  # معلومات الدواء
        "report": report,  # التقرير النصي
    }
