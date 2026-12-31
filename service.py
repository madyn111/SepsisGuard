# =============================================================================
#  مشروع SepsisGuard — نظام الإنذار المبكر لإنتان الدم
#  الملف: service.py
#  الوظيفة: طبقة الخدمة المشتركة — تحمّل النماذج مرة واحدة وتوفّر دوال جاهزة
#           (تنبؤ، تحليل بالوكيل، مواصفات حقول الإدخال) يستعملها الـ API والواجهة.
#  ملاحظة: فصلناها في ملف مستقل حتى لا يعيد استيراد app.py تحميل النماذج مرتين،
#          ولتفادي الاستيراد الدائري بين الواجهة والـ API.
# =============================================================================

from __future__ import annotations  # توقيعات أنواع حديثة

import json  # لقراءة metadata.json
from pathlib import Path  # للمسارات
from typing import Any  # أنواع مرنة

import joblib  # لتحميل النماذج المحفوظة
import numpy as np  # للعمليات العددية
import pandas as pd  # لتجهيز صفوف البيانات

from agent.report import analyze_case  # عقل الوكيل (تنبؤ + SHAP + PubMed + تقرير)
from ml.config import FEATURE_LABELS, FEATURE_UNITS, MODEL_FEATURES, SEX_OPTIONS  # إعدادات مشتركة
from ml.features import add_clinical_features  # هندسة الميزات عند التنبؤ

# -----------------------------------------------------------------------------
# 1) المسارات وتحميل النماذج والمعلومات (مرة واحدة عند الإقلاع)
# -----------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent  # مجلد المشروع
MODEL_DIR = BASE_DIR / "models"  # مجلد النماذج
METADATA_PATH = MODEL_DIR / "metadata.json"  # ملف المعلومات

if not METADATA_PATH.exists():  # التأكد من وجود المعلومات
    raise FileNotFoundError("models/metadata.json غير موجود. شغّل الـ Notebook أولاً.")

METADATA: dict[str, Any] = json.loads(METADATA_PATH.read_text(encoding="utf-8"))  # قراءة المعلومات

BEST_KEY: str = METADATA["best_model"]  # مفتاح أفضل نموذج


class LazyModels:
    """حاوية النماذج: تحمّل كل نموذج عند أول استخدام فقط.

    السبب: استضافات مجانية بذاكرة صغيرة — لا داعي لحمل ٤ نماذج إن كان
    الاستخدام الشائع يحتاج الأفضل فقط. الواجهة تُحاكي dict تمامًا.
    """

    def __init__(self, meta: dict[str, Any], folder: Path, preload: str | None = None) -> None:
        self._meta = meta  # معلومات النماذج
        self._folder = folder  # مجلد النماذج
        self._cache: dict[str, Any] = {}  # المُحمَّل فعليًا
        if preload:  # نُحمّل الأفضل مسبقًا ليكون أول طلب سريعًا
            self._load(preload)

    def _load(self, key: str) -> Any:
        """يحمّل نموذجًا من القرص ويحفظه في الذاكرة."""
        if key not in self._cache:
            self._cache[key] = joblib.load(self._folder / self._meta[key]["file"])
        return self._cache[key]

    # --- واجهة شبيهة بـ dict ---
    def __getitem__(self, key: str) -> Any:
        return self._load(key)

    def __contains__(self, key: object) -> bool:
        return key in self._meta

    def __iter__(self):
        return iter(self._meta)

    def __len__(self) -> int:
        return len(self._meta)

    def keys(self):
        return self._meta.keys()

    def items(self):
        return [(k, self._load(k)) for k in self._meta]

    def values(self):
        return [self._load(k) for k in self._meta]


MODELS = LazyModels(METADATA["models"], MODEL_DIR, preload=BEST_KEY)  # النماذج (تحميل ذكي)
BEST_MODEL = MODELS[BEST_KEY]  # كائن أفضل نموذج

# -----------------------------------------------------------------------------
# 2) تجميع حقول الإدخال لعرضها في الواجهة (بيانات المريض / العلامات / التحاليل)
# -----------------------------------------------------------------------------
FIELD_GROUPS = {  # تجميع الحقول لعرضها في أقسام
    "بيانات المريض": ["Age", "Sex"],
    "العلامات الحيوية": ["HR", "O2Sat", "Temp", "SBP", "DBP", "MAP", "Resp", "GCS"],
    "التحاليل المخبرية": ["WBC", "Platelets", "Creatinine", "Lactate", "Bilirubin",
                          "Glucose", "BUN", "pH", "CRP", "Hct"],
}

# خطوات الإدخال المنطقية لكل حقل (لضبط أزرار +/- وحقول الأرقام)
FIELD_STEPS = {
    "Age": 1, "GCS": 1, "HR": 1, "O2Sat": 1, "Temp": 0.1, "SBP": 1, "DBP": 1,
    "MAP": 1, "Resp": 1, "WBC": 0.1, "Platelets": 1, "Creatinine": 0.1,
    "Lactate": 0.1, "Bilirubin": 0.1, "Glucose": 1, "BUN": 1, "pH": 0.01,
    "CRP": 1, "Hct": 1,
}

# الميزات المشتقة التي تُحسب آلياً ولا تُدخل يدوياً
DERIVED_FEATURES = ("ShockIndex", "PulsePressure", "SIRS", "qSOFA", "MAP_low",
                    "Temp_abnormal", "Lactate_high", "Resp_distress")

# الحدود السريرية المسموحة لكل حقل (أوسع من حدود بيانات التدريب، لكنها آمنة طبياً)
CLINICAL_RANGES = {
    "Age": (1, 120), "Sex": (0, 1), "HR": (20, 250), "O2Sat": (50, 100), "Temp": (30, 43),
    "SBP": (40, 260), "DBP": (20, 160), "MAP": (20, 200), "Resp": (4, 70), "GCS": (3, 15),
    "WBC": (0.1, 80), "Platelets": (5, 800), "Creatinine": (0.1, 15), "Lactate": (0.1, 30),
    "Bilirubin": (0.1, 40), "Glucose": (20, 700), "BUN": (2, 200), "pH": (6.5, 7.8),
    "CRP": (0, 600), "Hct": (10, 70),
}


def build_input_specs() -> dict[str, dict]:
    """يبني وصفاً لكل حقل إدخال: التسمية، الوحدة، الحدود، القيمة الافتراضية، الخطوة."""
    specs: dict[str, dict] = {}  # النتيجة
    for key, rng in METADATA["feature_ranges"].items():  # المرور على الحدود المحفوظة
        if key in DERIVED_FEATURES:  # تخطّي الميزات المشتقة (تُحسب آلياً)
            continue
        low, high = CLINICAL_RANGES.get(key, (float(rng["min"]), float(rng["max"])))  # الحدود
        specs[key] = {  # وصف الحقل
            "key": key,
            "label": FEATURE_LABELS.get(key, key),  # الاسم العربي
            "unit": FEATURE_UNITS.get(key, ""),  # الوحدة
            "min": float(low),  # الأدنى المسموح
            "max": float(high),  # الأعلى المسموح
            "default": round(float(rng["median"]), 2),  # القيمة الافتراضية (الوسيط)
            "step": FIELD_STEPS.get(key, 1),  # الخطوة
        }
    return specs


INPUT_SPECS = build_input_specs()  # تُبنى مرة واحدة عند الإقلاع

# قائمة النماذج ومقاييسها (لجدول المقارنة في الواجهة)
MODEL_ROWS = [
    {"key": k, "name": v["name"], "is_best": k == BEST_KEY, **v["test_metrics"]}
    for k, v in METADATA["models"].items()
]


# -----------------------------------------------------------------------------
# 3) دوال التنبؤ والتحليل
# -----------------------------------------------------------------------------
def engineer(patient: dict) -> pd.DataFrame:
    """يحوّل قاموس مريض واحد إلى مصفوفة الميزات النهائية بترتيب التدريب."""
    df = pd.DataFrame([patient])  # صف واحد
    df = add_clinical_features(df)  # هندسة الميزات (Shock Index، SIRS، qSOFA...)
    return df[MODEL_FEATURES]  # الميزات بترتيب التدريب


def predict_one(key: str | None, patient: dict) -> dict:
    """تنبؤ بنموذج واحد محدد (أو الأفضل إن لم يُحدَّد)."""
    key = key or BEST_KEY  # النموذج المطلوب أو الأفضل
    x = engineer(patient)  # الميزات
    prob = float(MODELS[key].predict_proba(x)[0, 1])  # احتمال الإنتان
    return {
        "model": key,
        "prediction": int(prob >= 0.5),
        "probability_sepsis": round(prob, 4),
        "probability_no_sepsis": round(1 - prob, 4),
    }


def predict_all(patient: dict) -> dict:
    """تنبؤ بكل النماذج الأربعة للمقارنة."""
    x = engineer(patient)  # الميزات
    results = []  # النتائج
    for key, model in MODELS.items():  # المرور على النماذج
        prob = float(model.predict_proba(x)[0, 1])  # الاحتمال
        results.append({
            "model_key": key,
            "model_name": METADATA["models"][key]["name"],
            "prediction": int(prob >= 0.5),
            "probability_sepsis": round(prob, 4),
            "is_best": key == BEST_KEY,
        })
    return {"best_model": BEST_KEY, "results": results}


def run_agent(patient: dict, use_pubmed: bool = True, use_openfda: bool = False) -> dict:
    """يشغّل الوكيل الكامل (تنبؤ + SHAP + PubMed + تقرير) ويعيد كل النتائج."""
    result = analyze_case(
        BEST_MODEL, patient,
        top_k=METADATA["agent"]["top_reasons"],
        use_pubmed=use_pubmed, use_openfda=use_openfda,
    )
    result["best_model"] = BEST_KEY  # اسم النموذج المستخدم
    return result
