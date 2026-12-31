# =============================================================================
#  مشروع SepsisGuard — نظام الإنذار المبكر لإنتان الدم
#  الملف: ml/features.py
#  الوظيفة: تنظيف البيانات الطبية وتعويض النقص وهندسة الميزات السريرية الحقيقية
#           (Shock Index، SIRS، qSOFA، متوسط الضغط...).
#           تُستخدم هذه الدوال في الـ Notebook (للبناء) وفي app.py (للتشغيل).
# =============================================================================

from __future__ import annotations  # لتوقيعات أنواع حديثة

import numpy as np  # للعمليات العددية
import pandas as pd  # للتعامل مع الجداول

import warnings  # لإخفاء تحذير الاستيراد التجريبي في الإصدارات الحديثة

try:  # توافق مع إصدارات scikit-learn القديمة التي تتطلب تفعيلاً تجريبياً
    with warnings.catch_warnings():  # نُخفي تحذير الإصدارات الحديثة
        warnings.simplefilter("ignore")  # تجاهل التحذير فقط هنا
        from sklearn.experimental import enable_iterative_imputer  # noqa: F401
except Exception:  # في الإصدارات الحديثة صار IterativeImputer مستقراً
    pass  # لا نفعل شيئاً
from sklearn.impute import IterativeImputer  # لتعويض القيم المفقودة بنموذج انحدار تكراري

from .config import LAB_COLUMNS, VITAL_COLUMNS  # قوائم الأعمدة

# الأعمدة الرقمية التي نعوّض نقصها ونعالج شواذها
VALUE_COLUMNS = VITAL_COLUMNS + LAB_COLUMNS


def sort_and_drop_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    """يرتّب الصفوف حسب (المريض، الساعة) ويحذف أي تكرار، وهو شرط أساسي لتعويض
    النقص بأسلوب Forward-Fill لكل مريض على حدة."""
    out = df.sort_values(["patient_id", "hour"]).drop_duplicates(["patient_id", "hour"])  # ترتيب ثم حذف المكرر
    return out.reset_index(drop=True)  # إعادة ترقيم الصفوف ليكون متسلسلاً نظيفاً


def impute_missing_per_patient(df: pd.DataFrame) -> pd.DataFrame:
    """يعوّض القيم المفقودة على مرحلتين:
      1) Forward-Fill ثم Backward-Fill *لكل مريض على حدة* (الأنسب للسلاسل الزمنية الطبية).
      2) ما تبقّى (مثل نقص قياس أول ساعة) يُكمل بـ IterativeImputer (انحدار تكراري بين الميزات).
    """
    out = df.copy()  # نسخة مستقلة
    cols = VALUE_COLUMNS  # الأعمدة التي نعوّضها

    # (1) Forward/Backward Fill لكل مريض (آخر قيمة معروفة تُنقل للأمام داخل إقامة نفس المريض)
    out[cols] = out.groupby("patient_id")[cols].ffill()  # تعبئة إلى الأمام
    out[cols] = out.groupby("patient_id")[cols].bfill()  # تعبئة إلى الخلف لمن لم يُقَس في البداية

    # (2) تعويض ما تبقّى (لا يزال فيه NaN) بالمُعيِّن التكراري لتفادي الاعتماد على قيمة واحدة
    still_missing = out[cols].isna().any(axis=1)  # الصفوف التي ما زال فيها نقص
    if still_missing.any():  # إذا وُجد نقص متبقٍ فعلاً
        complete = out.loc[~still_missing, cols]  # الصفوف الكاملة (نستخدمها لتدريب المُعيِّن)
        sample = complete.sample(  # نأخذ عيّنة معقولة لتسريع التدريب فقط
            n=min(3000, len(complete)), random_state=42  # بحد أعلى 3000 صف
        ) if len(complete) else complete  # نحمي من الحالة الفارغة
        imputer = IterativeImputer(max_iter=10, random_state=42)  # إنشاء المُعيِّن التكراري
        imputer.fit(sample)  # تدريبه على الصفوف الكاملة (تعلّم العلاقات بين الميزات)
        out.loc[still_missing, cols] = imputer.transform(out.loc[still_missing, cols])  # تعويض الصفوف الناقصة فقط

    return out  # إعادة الجدول بعد التعويض الكامل


def clip_outliers(df: pd.DataFrame, fence: float = 3.0) -> pd.DataFrame:
    """يكتشف القيم الشاذة بطريقة IQR ويثبّتها عند الحدود (Clipping) بدل حذف المريض.
    نستخدم سياجاً واسعاً (3×IQR) حتى لا نطمس إشارات طبية حقيقية مثل ارتفاع اللاكتات.
    """
    out = df.copy()  # نسخة مستقلة
    clip_cols = [c for c in VALUE_COLUMNS if c != "Temp"]  # نستثني الحرارة (التباين فيها إشارة مهمة)
    for col in clip_cols:  # المرور على الأعمدة
        q1, q3 = out[col].quantile(0.25), out[col].quantile(0.75)  # الربيعان الأول والثالث
        iqr = q3 - q1  # المدى الربيعي
        out[col] = out[col].clip(q1 - fence * iqr, q3 + fence * iqr)  # تثبيت القيم الشاذة عند الحدود
    return out  # إعادة الجدول بعد المعالجة


def add_clinical_features(df: pd.DataFrame) -> pd.DataFrame:
    """يبني الميزات السريرية الحقيقية التي يعتمد عليها الأطباء في تقييم الإنتان."""
    out = df.copy()  # نسخة مستقلة

    # (1) متوسط الضغط الشرياني: إن كان مفقوداً نحسبه من الانقباضي/الانبساطي
    map_from_bp = out["DBP"] + (out["SBP"] - out["DBP"]) / 3.0  # الصيغة الطبية المعروفة
    out["MAP"] = out["MAP"].fillna(map_from_bp)  # تعويض MAP المحسوب عند الحاجة

    # (2) مؤشر الصدمة Shock Index = النبض / الضغط الانقباضي (> 0.9 ينبئ بخطورة)
    out["ShockIndex"] = out["HR"] / out["SBP"]  # الحساب

    # (3) ضغط النبض Pulse Pressure = الانقباضي - الانبساطي
    out["PulsePressure"] = out["SBP"] - out["DBP"]  # الحساب

    # (4) درجة SIRS (0-4): حرارة، نبض، تنفس، كريات دم بيضاء
    temp_crit = ((out["Temp"] > 38) | (out["Temp"] < 36)).astype(int)  # حرارة غير طبيعية
    hr_crit = (out["HR"] > 90).astype(int)  # تسرّع القلب
    resp_crit = (out["Resp"] > 20).astype(int)  # تسرّع التنفس
    wbc_crit = ((out["WBC"] > 12) | (out["WBC"] < 4)).astype(int)  # خلل الكريات البيضاء
    out["SIRS"] = temp_crit + hr_crit + resp_crit + wbc_crit  # المجموع (0-4)

    # (5) درجة qSOFA (0-3): تنفس >=22، ضغط انقباضي <=100، تغيّر الوعي (GCS<15)
    out["qSOFA"] = (  # مقياس سريع للإنذار في العناية المركزة
        (out["Resp"] >= 22).astype(int)  # معيار التنفس
        + (out["SBP"] <= 100).astype(int)  # معيار الضغط
        + (out["GCS"] < 15).astype(int)  # معيار الوعي
    )

    # (6) مؤشرات تفسيرية إضافية (0/1) تُغني تقرير الوكيل
    out["MAP_low"] = (out["MAP"] < 65).astype(int)  # انخفاض متوسط الضغط
    out["Temp_abnormal"] = ((out["Temp"] > 38) | (out["Temp"] < 36)).astype(int)  # شذوذ الحرارة
    out["Lactate_high"] = (out["Lactate"] > 2).astype(int)  # ارتفاع اللاكتات
    out["Resp_distress"] = (out["Resp"] >= 22).astype(int)  # تسرّع التنفس

    return out  # إعادة الجدول بالميزات الجديدة


def clean_and_engineer(df: pd.DataFrame) -> pd.DataFrame:
    """خط التنظيف والهندسة الكامل بالترتيب الصحيح:
    ترتيب وحذف التكرار -> تعويض النقص لكل مريض -> معالجة الشواذ -> هندسة الميزات."""
    out = sort_and_drop_duplicates(df)  # 1) ترتيب وحذف التكرار
    out = impute_missing_per_patient(out)  # 2) تعويض النقص (ffill لكل مريض ثم IterativeImputer)
    out = clip_outliers(out)  # 3) تثبيت القيم الشاذة
    out = add_clinical_features(out)  # 4) هندسة الميزات الطبية
    return out  # إعادة البيانات النظيفة النهائية


if __name__ == "__main__":  # تجربة سريعة عند تشغيل الملف مباشرة
    from pathlib import Path  # لمعالجة المسارات

    raw = Path(__file__).resolve().parent.parent / "data" / "raw" / "sepsis_raw.csv"  # مسار البيانات الخام
    clean = Path(__file__).resolve().parent.parent / "data" / "sepsis_clean.csv"  # مسار البيانات النظيفة
    data = pd.read_csv(raw)  # قراءة الخام
    cleaned = clean_and_engineer(data)  # التنظيف والهندسة
    cleaned.to_csv(clean, index=False)  # حفظ النظيفة
    print("Raw shape:", data.shape, "| Clean shape:", cleaned.shape)  # الحجم قبل وبعد
    print("Remaining NaNs in value columns:", int(cleaned[VALUE_COLUMNS].isna().sum().sum()))  # يجب أن يكون صفراً
