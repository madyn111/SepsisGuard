# =============================================================================
#  مشروع SepsisGuard — نظام الإنذار المبكر لإنتان الدم
#  الملف: ml/simulate.py
#  الوظيفة: توليد مجموعة بيانات طبية *واقعية* تحاكي منحنى تدهور المريض في العناية
#           المركزة (على نمط تحدي PhysioNet 2019 لإنتان الدم)، لأن بيانات Kaggle
#           الأصلية تحتاج حساباً وتوكن. البيانات المولَّدة تحتفظ بنفس البنية الطبية
#           (علامات حيوية ساعية + تحاليل متقطّعة + تسمية SepsisLabel + قيم مفقودة).
# =============================================================================

from __future__ import annotations  # لتوقيعات أنواع حديثة

import numpy as np  # للعمليات العددية والمتجهات
import pandas as pd  # لبناء جدول البيانات

from .config import LAB_COLUMNS, RAW_COLUMNS  # قوائم الأعمدة المشتركة


def _clip(value, low, high):  # دالة صغيرة لتقييد قيمة داخل نطاق منطقي
    return float(min(max(value, low), high))  # نعيد القيمة بعد القص عند الحدود


def generate_raw_dataset(n_patients: int = 2000, seed: int = 42) -> pd.DataFrame:
    """يولّد جدولاً ساعياً لمجموعة من المرضى (سلاسل زمنية) مع تسمية الإنتان.

    الفكرة الطبية:
      - مرضى الإنتان يمرّون بـ«تدهور» تدريجي قبل ظهور الإنتان: ارتفاع النبض والتنفس
        والحرارة، انخفاض الضغط والأكسجين، وارتفاع اللاكتات وكريات الدم البيضاء...
      - نولّد متغيّر كامن اسمه s(t) يمثّل شدة التدهور، ونجعل العلامات الحيوية والتحاليل
        تستجيب له، ثم نضع SepsisLabel = 1 من ساعة ظهور الإنتان فصاعداً.
    """
    rng = np.random.default_rng(seed)  # مولّد أرقام عشوائية ببذرة ثابتة للتكرار
    rows: list[dict] = []  # قائمة نجمع فيها الصفوف

    for pid in range(n_patients):  # المرور على كل مريض
        # --- (أ) بيانات ثابتة لكل مريض ---
        age = _clip(rng.normal(63, 16), 18, 96)  # العمر: توزيع طبيعي حول 63
        sex = int(rng.integers(0, 2))  # الجنس: 0 أنثى، 1 ذكر
        los = int(rng.integers(12, 73))  # مدة الإقامة بالساعات (12-72)

        # --- (ب) هل المريض سيصاب بالإنتان؟ ---
        is_septic = bool(rng.random() < 0.42)  # ~42% من المرضى يصابون بالإنتان
        if is_septic:  # للمريض المصاب نحدّد ساعة الظهور وشدّته
            onset = int(rng.integers(int(0.25 * los), max(int(0.25 * los) + 1, int(0.9 * los))))  # ساعة ظهور الإنتان
            severity = float(rng.uniform(0.55, 1.35))  # شدة التدهور (متباينة: بعض الحالات خفيفة)
            ramp_start = max(0, onset - int(0.4 * los))  # بداية التدهور التدريجي (قبل الظهور بـ~40% من الإقامة)
            confound = 0.0  # المريض المصاب لا يُضاف له التهاب مصطنع
        else:  # مريض غير مصاب: تقلّبات خفيفة فقط
            onset = None  # لا توجد ساعة ظهور
            severity = float(rng.uniform(0.0, 0.22))  # شدة ضعيفة
            ramp_start = 0  # لا يوجد تدهور حقيقي
            # 25% من غير المصابين لديهم التهاب/SIRS بلا إنتان (حالات مُلبِسة، كما في الواقع)
            confound = float(rng.uniform(0.35, 0.8)) if rng.random() < 0.25 else 0.0

        # أوزان استجابة خاصة بكل مريض: لا يستجيب كل المرضى بنفس الشدة لكل مؤشر (تباين طبي)
        resp = {  # مضاعف لكل مجموعة مؤشرات (حول 1.0 بتباين 30%)
            key: float(rng.normal(1.0, 0.3))  # المؤشر
            for key in ["hr", "resp", "temp", "bp", "o2", "wbc", "plt", "cr", "lac",  # القائمة كاملة
                        "bili", "glu", "bun", "ph", "crp", "hct"]  # نهاية القائمة
        }

        # --- (ج) القيم الأساسية (خط الأساس) لكل مريض قبل التدهور ---
        base = {  # إحداثيات خط الأساس مع تباين بين المرضى
            "HR": rng.normal(82, 13),
            "O2Sat": rng.normal(97, 2),
            "Temp": rng.normal(36.8, 0.35),
            "SBP": rng.normal(126, 16),
            "DBP": rng.normal(74, 10),
            "Resp": rng.normal(17, 3),
            "WBC": rng.normal(9, 2.4),
            "Platelets": rng.normal(250, 60),
            "Creatinine": rng.normal(1.0, 0.3),
            "Lactate": rng.normal(1.2, 0.35),
            "Bilirubin": rng.normal(0.8, 0.35),
            "Glucose": rng.normal(120, 30),
            "BUN": rng.normal(16, 6),
            "pH": rng.normal(7.39, 0.03),
            "CRP": rng.normal(8, 6),
            "Hct": rng.normal(40, 4),
        }

        # --- (د) جدول قياس التحاليل (كل تحليل يُقاس كل 6-12 ساعة) ---
        lab_schedule: dict[str, set[int]] = {}  # لكل تحليل: مجموعة الساعات التي قيس فيها
        for lab in LAB_COLUMNS:  # المرور على التحاليل
            interval = int(rng.integers(6, 13))  # الفاصل بين قياسين
            start = int(rng.integers(0, interval))  # أول ساعة قياس
            times = set(range(start, los, interval))  # ساعات القياس المنتظمة
            if is_septic:  # عند مريض الإنتان تُقاس التحاليل أكثر قرب ساعة الظهور
                times.add(max(0, onset - 1))  # قياس قبل الظهور بساعة
                times.add(min(los - 1, onset))  # قياس عند الظهور
            lab_schedule[lab] = times  # خزّن الجدول لهذا التحليل

        # --- (هـ) توليد صف لكل ساعة ---
        for t in range(los):  # المرور على ساعات الإقامة
            # حساب شدّة التدهور s(t) حسب مسار المريض
            if is_septic:  # مسار الإنتان: ثابت ثم يصعد تدريجياً حتى الظهور ثم يستمر
                if t <= ramp_start:  # قبل بداية التدهور
                    s = 0.0  # لا تدهور
                elif t <= onset:  # بين بداية التدهور والظهور (تصاعدي)
                    s = severity * (t - ramp_start) / max(1, (onset - ramp_start))  # صعود خطّي
                else:  # بعد ظهور الإنتان (تدهور مستمر)
                    s = severity + 0.35 * severity * (t - onset) / max(1, (los - onset))  # استمرار الصعود
            else:  # مريض غير مصاب: تذبذب خفيف حول الصفر
                s = severity * (0.5 + 0.5 * np.sin(t / 6.0))  # موجة صغيرة

            # «الدافع الفسيولوجي» = تدهور الإنتان + الالتهاب الملبِس (إن وُجد)
            drive = s + confound  # القيمة التي تحرّك العلامات الحيوية والتحاليل

            # --- العلامات الحيوية: تستجيب لشدّة التدهور (مع وزن استجابة خاص بكل مريض) ---
            hr = base["HR"] + 30 * resp["hr"] * drive + rng.normal(0, 6.5) + 3 * np.sin(t / 8)  # النبض يرتفع
            resp_rate = base["Resp"] + 10 * resp["resp"] * drive + rng.normal(0, 2.6)  # التنفس يتسارع
            temp = base["Temp"] + 1.7 * resp["temp"] * drive + rng.normal(0, 0.3)  # الحرارة ترتفع
            sbp = base["SBP"] - 32 * resp["bp"] * drive + rng.normal(0, 9)  # الضغط الانقباضي يهبط
            dbp = base["DBP"] - 16 * resp["bp"] * drive + rng.normal(0, 6.5)  # الضغط الانبساطي يهبط
            mapv = dbp + (sbp - dbp) / 3.0 + rng.normal(0, 4)  # متوسط الضغط مشتق من الانقباضي/الانبساطي
            o2 = base["O2Sat"] - 9 * resp["o2"] * drive + rng.normal(0, 1.8)  # تشبّع الأكسجين ينخفض
            gcs = 15 - int(max(0.0, (drive - 0.75)) * 5)  # الوعي يتأثر عند التدهور الشديد فقط
            gcs = int(_clip(gcs + rng.integers(-1, 1), 6, 15))  # تقييد جلاسكو بين 6 و15

            # --- التحاليل: تستجيب أيضاً لكن تُقاس متقطّعاً ---
            wbc = base["WBC"] + 6 * resp["wbc"] * drive + rng.normal(0, 1.3)  # كريات الدم البيضاء ترتفع
            platelets = base["Platelets"] - 90 * resp["plt"] * drive + rng.normal(0, 22)  # الصفائح تنخفض
            creatinine = base["Creatinine"] + 0.85 * resp["cr"] * drive + rng.normal(0, 0.12)  # الكرياتينين يرتفع
            lactate = base["Lactate"] + 2.4 * resp["lac"] * drive + rng.normal(0, 0.28)  # اللاكتات يرتفع
            bilirubin = base["Bilirubin"] + 0.7 * resp["bili"] * drive + rng.normal(0, 0.12)  # البيليروبين يرتفع
            glucose = base["Glucose"] + 30 * resp["glu"] * drive + rng.normal(0, 18)  # السكر يتأثر
            bun = base["BUN"] + 12 * resp["bun"] * drive + rng.normal(0, 3)  # اليوريا ترتفع
            ph = base["pH"] - 0.06 * resp["ph"] * drive + rng.normal(0, 0.02)  # الـ pH ينخفض (حماض)
            crp = base["CRP"] + 60 * resp["crp"] * drive + rng.normal(0, 8)  # البروتين التفاعلي يرتفع
            hct = base["Hct"] - 3 * resp["hct"] * drive + rng.normal(0, 1.6)  # الهيماتوكريت ينخفض

            # --- تجميع الصف مع تقييد القيم (clamp) داخل نطاقات طبية ---
            row = {  # قاموس يمثّل سطر ساعة واحدة
                "patient_id": pid,  # معرف المريض
                "hour": t,  # الساعة
                "Age": round(age, 0),  # العمر
                "Sex": sex,  # الجنس
                "HR": int(_clip(hr, 30, 220)),  # النبض
                "O2Sat": int(_clip(o2, 70, 100)),  # تشبّع الأكسجين
                "Temp": round(_clip(temp, 34.5, 41.5), 1),  # الحرارة
                "SBP": int(_clip(sbp, 55, 220)),  # الضغط الانقباضي
                "DBP": int(_clip(dbp, 30, 130)),  # الضغط الانبساطي
                "MAP": int(_clip(mapv, 40, 150)),  # متوسط الضغط
                "Resp": int(_clip(resp_rate, 6, 60)),  # التنفس
                "GCS": gcs,  # الوعي
                "WBC": round(_clip(wbc, 1.0, 45.0), 1),  # كريات الدم البيضاء
                "Platelets": int(_clip(platelets, 10, 600)),  # الصفائح
                "Creatinine": round(_clip(creatinine, 0.3, 8.0), 2),  # الكرياتينين
                "Lactate": round(_clip(lactate, 0.3, 15.0), 1),  # اللاكتات
                "Bilirubin": round(_clip(bilirubin, 0.1, 20.0), 2),  # البيليروبين
                "Glucose": int(_clip(glucose, 40, 500)),  # السكر
                "BUN": int(_clip(bun, 3, 120)),  # اليوريا
                "pH": round(_clip(ph, 6.8, 7.6), 2),  # الـ pH
                "CRP": round(_clip(crp, 0.0, 400.0), 1),  # CRP
                "Hct": int(_clip(hct, 15, 60)),  # الهيماتوكريت
                "SepsisLabel": int(is_septic and onset is not None and t >= onset),  # الهدف: 1 عند/بعد ظهور الإنتان
            }

            # --- (و) إدخال القيم المفقودة بشكل واقعي ---
            # (1) العلامات الحيوية: فجوات جهازية عشوائية قليلة
            for vital, miss_prob in [("HR", 0.03), ("O2Sat", 0.05), ("Temp", 0.06),  # احتمالات الفقدان
                                     ("SBP", 0.03), ("DBP", 0.04), ("MAP", 0.04),  # لكل علامة حيوية
                                     ("Resp", 0.03), ("GCS", 0.05)]:  # نهاية القائمة
                if rng.random() < miss_prob:  # إذا وقع الفقدان
                    row[vital] = np.nan  # اجعل القيمة مفقودة
            # (2) التحاليل: مفقودة إلا في ساعات القياس المجدولة
            for lab in LAB_COLUMNS:  # المرور على التحاليل
                if t not in lab_schedule[lab]:  # إذا لم تكن هذه الساعة ضمن ساعات القياس
                    row[lab] = np.nan  # اجعل القيمة مفقودة (هذا سبب النقص الكبير في التحاليل)

            rows.append(row)  # أضف السطر الناتج

    df = pd.DataFrame(rows, columns=RAW_COLUMNS)  # بناء الجدول بالترتيب الصحيح للأعمدة
    return df  # إعادة الجدول الناتج


if __name__ == "__main__":  # عند تشغيل الملف مباشرة (للتجربة السريعة)
    from pathlib import Path  # لمعالجة المسارات

    out_dir = Path(__file__).resolve().parent.parent / "data" / "raw"  # مجلد البيانات الخام
    out_dir.mkdir(parents=True, exist_ok=True)  # إنشاؤه إن لم يوجد
    data = generate_raw_dataset(n_patients=2000, seed=42)  # توليد البيانات
    out_file = out_dir / "sepsis_raw.csv"  # مسار الحفظ
    data.to_csv(out_file, index=False)  # حفظ الملف
    print("Saved raw dataset:", out_file)  # تأكيد
    print("Shape:", data.shape)  # الحجم
    print("Positive rate (rows):", round(data["SepsisLabel"].mean(), 4))  # نسبة صفوف الإنتان
    print("Positive patients:", data.groupby("patient_id")["SepsisLabel"].max().mean().round(3))  # نسبة المرضى المصابين
