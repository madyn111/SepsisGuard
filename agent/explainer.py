# =============================================================================
#  مشروع SepsisGuard — نظام الإنذار المبكر لإنتان الدم
#  الملف: agent/explainer.py
#  الوظيفة: «تفسير» قرار النموذج باستخدام SHAP:
#           - كم ساهم كل مؤشر طبي في رفع/خفض خطر الإنتان لمريض واحد.
#           - ترجمة المساهمات إلى عبارات عربية مفهومة للطبيب.
#           - رسم SHAP Force Plot كصورة (Base64) للعرض في الواجهة.
# =============================================================================

from __future__ import annotations  # لتوقيعات أنواع حديثة

import base64  # لتحويل صورة الرسم إلى نص Base64 يمكن إرساله في JSON
import io  # للتعامل مع الصورة في الذاكرة

import numpy as np  # للعمليات العددية
import pandas as pd  # للتعامل مع صف البيانات

from ml.config import (  # الاستعانة بأسماء الميزات ونطاقاتها الطبيعية
    FEATURE_LABELS,  # الأسماء العربية
    FEATURE_UNITS,  # الوحدات
    HIGH_LABEL,  # وصف «مرتفع»
    LOW_LABEL,  # وصف «منخفض»
    NORMAL_LABEL,  # وصف «طبيعي»
    NORMAL_RANGES,  # النطاقات الطبيعية
)

# المؤشرات الثنائية (0/1) التي نفسّرها بكلمة «وجود/لا يوجد»
BINARY_FLAGS = {"MAP_low", "Temp_abnormal", "Lactate_high", "Resp_distress"}


def describe_feature(feature: str, value: float) -> str:
    """يحوّل قيمة مؤشر طبي إلى وصف عربي مفهوم (مرتفع/منخفض/طبيعي) مع الوحدة."""
    label = FEATURE_LABELS.get(feature, feature)  # الاسم العربي للمؤشر
    unit = FEATURE_UNITS.get(feature, "")  # وحدة القياس إن وُجدت

    if feature in BINARY_FLAGS:  # المؤشرات الثنائية
        return f"وجود {label}" if value >= 0.5 else f"غياب {label}"  # وجود/غياب
    if feature == "SIRS":  # درجة SIRS من 4
        return f"درجة SIRS = {int(round(value))} من 4"
    if feature == "qSOFA":  # درجة qSOFA من 3
        return f"درجة qSOFA = {int(round(value))} من 3"
    if feature == "Sex":  # الجنس
        return "الجنس: ذكر" if value >= 0.5 else "الجنس: أنثى"

    lo, hi = NORMAL_RANGES.get(feature, (None, None))  # حدود النطاق الطبيعي
    shown = f"{value:g}" + (f" {unit}" if unit else "")  # القيمة مع الوحدة
    if lo is not None and value > hi:  # القيمة أعلى من الطبيعي
        quality = HIGH_LABEL  # وصف مرتفع
    elif lo is not None and value < lo:  # القيمة أقل من الطبيعي
        quality = LOW_LABEL  # وصف منخفض
    else:  # داخل النطاق
        quality = NORMAL_LABEL  # وصف طبيعي
    return f"{label} = {shown} ({quality})"  # النص النهائي


def _to_dense(matrix):  # يحوّل أي مصفوفة متناثرة إلى كثيفة
    return matrix.toarray() if hasattr(matrix, "toarray") else np.asarray(matrix)  # dense


def explain_row(pipeline, x_row: pd.DataFrame, top_k: int = 8, probability: float | None = None) -> dict:
    """يحسب مساهمات SHAP لمريض واحد ويعيد مساهمات مرتّبة + أسباب عربية + صورة Force Plot.

    pipeline: نموذج محفوظ على شكل Pipeline (خطوات المعالجة ثم المصنّف آخر خطوة).
    x_row:    صف واحد (DataFrame) بترتيب أعمدة MODEL_FEATURES.
    probability: احتمال الإنتان؛ يُستخدم لاختيار صياغة الأسباب (رفع الخطر أو خفضه).
    """
    import shap  # نستورد shap هنا (مكتبة ثقيلة تُحمّل عند الحاجة فقط)
    import matplotlib  # للرسم
    matplotlib.use("Agg")  # خلفية بلا واجهة رسومية (للخوادم)
    import matplotlib.pyplot as plt  # لإنشاء الرسم

    feature_names = list(x_row.columns)  # أسماء الميزات بترتيبها
    pre_steps = pipeline[:-1]  # كل خطوات المعالجة قبل المصنّف
    model = pipeline[-1]  # المصنّف (آخر خطوة)

    x_transformed = _to_dense(pre_steps.transform(x_row))  # تحويل الصف بنفس معالجة التدريب

    # اختيار المُفسِّر المناسب: TreeExplainer للأشجار، وإلا LinearExplainer
    try:
        explainer = shap.TreeExplainer(model)  # المُفسِّر الشجري (سريع ودقيق)
        explanation = explainer(x_transformed)  # كائن Explanation للصف
        base_value = float(np.ravel(explanation.base_values)[0])  # القيمة الأساسية (متوسط توقّع النموذج)
        values = np.ravel(explanation.values)  # مساهمات SHAP لكل ميزة
    except Exception:  # في حال كان النموذج خطّياً
        bg = np.zeros((1, x_transformed.shape[1]))  # خلفية صفرية بسيطة
        explainer = shap.LinearExplainer(model, bg)  # المُفسِّر الخطّي
        values = np.ravel(explainer.shap_values(x_transformed)[0])  # المساهمات
        base_value = float(np.ravel(explainer.expected_value)[0])  # القيمة الأساسية

    values = values[: len(feature_names)]  # ضمان أن عدد المساهمات = عدد الميزات

    # ترتيب الميزات حسب قوة التأثير المطلق (الأهم أولاً)
    order = np.argsort(-np.abs(values))  # فهارس مرتّبة تنازلياً
    contributions = []  # قائمة المساهمات
    for idx in order:  # المرور على الميزات حسب الأهمية
        feature = feature_names[idx]  # اسم الميزة
        value = float(np.ravel(x_row.values)[idx])  # قيمتها لدى المريض
        shap_value = float(values[idx])  # مساهمتها
        contributions.append({  # تجميع المعلومات
            "feature": feature,  # اسم الميزة
            "label": FEATURE_LABELS.get(feature, feature),  # الاسم العربي
            "value": round(value, 3),  # القيمة
            "shap": round(shap_value, 4),  # المساهمة
            "direction": "up" if shap_value > 0 else "down",  # رفع/خفض الخطر
            "text": describe_feature(feature, value),  # الوصف العربي
        })

    # بناء أسباب واضحة للطبيب: نتّبع اتجاه الخطر العام للمريض
    up_reasons = []  # عوامل ترفع الخطر
    down_reasons = []  # عوامل تخفض الخطر
    for item in contributions:  # المرور على المساهمات المرتّبة
        if item["shap"] > 0:  # عامل رافع
            up_reasons.append(f"{item['text']} — يرفع الخطر")  # صياغة
        elif item["shap"] < 0:  # عامل خافض
            down_reasons.append(f"{item['text']} — يخفض الخطر")  # صياغة

    # إن كان الخطر مرتفعاً (أو غير محدَّد) نعرض العوامل الرافعة، وإلا نعرض الخافضة
    high_risk = (probability is None) or (probability >= 0.5)  # تحديد الاتجاه
    reasons = (up_reasons if high_risk else down_reasons)[:top_k]  # اختيار القائمة
    if not reasons:  # في حال لم تتوفر قائمة مناسبة
        reasons = [f"{contributions[0]['text']} — العامل الأكثر تأثيراً"]  # اذكر الأهم فقط

    image_b64 = None  # صورة Force Plot (اختيارية)
    try:  # نحاول رسم Force Plot بحسب مكتبة shap
        plt.figure()  # شكل جديد
        shap.plots.force(  # رسم مخطط القوة
            base_value,  # القيمة الأساسية
            values,  # المساهمات
            features=np.ravel(x_row.values),  # القيم الأصلية
            feature_names=feature_names,  # أسماء الميزات
            matplotlib=True,  # استخدم matplotlib
            show=False,  # لا تعرض الآن
        )  # نهاية الرسم
        buf = io.BytesIO()  # مخزن مؤقت في الذاكرة
        plt.savefig(buf, format="png", dpi=110, bbox_inches="tight")  # حفظ الصورة
        plt.close("all")  # إغلاق الشكل لتحرير الذاكرة
        image_b64 = base64.b64encode(buf.getvalue()).decode("ascii")  # تحويل الصورة إلى Base64
    except Exception:  # في حال فشل الرسم (اختلاف إصدارات)
        image_b64 = _fallback_bar_image(contributions[:10])  # ارسم مخططاً بديلاً بسيطاً

    return {  # إعادة نتيجة التفسير كاملة
        "base_value": round(base_value, 4),  # القيمة الأساسية
        "contributions": contributions,  # كل المساهمات
        "top_contributions": contributions[:top_k],  # أهم المساهمات
        "reasons": reasons,  # الأسباب النصية العربية (حسب اتجاه الخطر)
        "reasons_up": up_reasons[:top_k],  # عوامل ترفع الخطر
        "reasons_down": down_reasons[:top_k],  # عوامل تخفض الخطر
        "force_plot_png": image_b64,  # صورة مخطط القوة Base64
    }


def _fallback_bar_image(contributions: list[dict]) -> str:
    """يرسم مخطط أعمدة أفقي بديل يوضّح مساهمات أهم الميزات عند تعذّر Force Plot."""
    import matplotlib  # للرسم
    matplotlib.use("Agg")  # بلا واجهة
    import matplotlib.pyplot as plt  # الرسم

    labels = [c["label"] for c in contributions][::-1]  # أسماء عربية معكوسة للترتيب
    values = [c["shap"] for c in contributions][::-1]  # القيم
    colors = ["#e74c3c" if v > 0 else "#2ecc71" for v in values]  # أحمر للرافع وأخضر للمخفّض
    plt.figure(figsize=(8, 5))  # حجم الرسم
    plt.barh(labels, values, color=colors)  # أعمدة أفقية
    plt.axvline(0, color="black", linewidth=0.8)  # خط الصفر
    plt.title("SHAP contributions to sepsis risk")  # عنوان
    plt.xlabel("Contribution (log-odds)")  # محور القيم
    buf = io.BytesIO()  # مخزن مؤقت
    plt.savefig(buf, format="png", dpi=110, bbox_inches="tight")  # حفظ
    plt.close("all")  # إغلاق
    return base64.b64encode(buf.getvalue()).decode("ascii")  # إرجاع Base64
