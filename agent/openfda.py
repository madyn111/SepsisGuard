# =============================================================================
#  مشروع SepsisGuard — نظام الإنذار المبكر لإنتان الدم
#  الملف: agent/openfda.py  (أداة اختيارية إضافية)
#  الوظيفة: الاستعلام من واجهة OpenFDA الأمريكية للتحقق من معلومات المضادات
#           الحيوية (دواعي الاستعمال، التحذيرات، التفاعلات الدوائية).
# =============================================================================

from __future__ import annotations  # لتوقيعات أنواع حديثة

import requests  # لإرسال طلبات HTTP

DRUG_LABEL_URL = "https://api.fda.gov/drug/label.json"  # واجهة ملصقات الأدوية
DRUG_EVENT_URL = "https://api.fda.gov/drug/event.json"  # واجهة الأحداث الضائرة

# أمثلة مضادات حيوية شائعة الاستخدام في الإنتان (للاسترشاد فقط، ليست وصفة طبية)
COMMON_ANTIBIOTICS = ["piperacillin tazobactam", "ceftriaxone", "meropenem", "vancomycin"]


def drug_label_info(drug_name: str, timeout: int = 20) -> dict:
    """يجلب ملخص معلومات الملصق الرسمي لدواء (دواعي الاستعمال + تحذيرات + تفاعلات)."""
    try:  # نغلّف لضمان صمود الوكيل
        params = {  # معاملات البحث
            "search": f'openfda.generic_name:"{drug_name}" OR openfda.brand_name:"{drug_name}"',  # البحث بالاسم
            "limit": 1,  # ملصق واحد
        }
        resp = requests.get(DRUG_LABEL_URL, params=params, timeout=timeout)  # الطلب
        resp.raise_for_status()  # التحقق
        data = resp.json().get("results", [])  # النتائج
        if not data:  # لا نتائج
            return {"drug": drug_name, "found": False}  # أعِد عدم الإيجاد
        label = data[0]  # أول ملصق
        return {  # إرجاع ملخص مختصر
            "drug": drug_name,  # اسم الدواء
            "found": True,  # تم الإيجاد
            "indications": _first(label.get("indications_and_usage", []), 400),  # دواعي الاستعمال
            "warnings": _first(label.get("warnings", []) or label.get("boxed_warning", []), 400),  # التحذيرات
            "interactions": _first(label.get("drug_interactions", []), 400),  # التفاعلات الدوائية
        }
    except Exception as exc:  # في حال أي خطأ
        return {"drug": drug_name, "found": False, "error": str(exc)}  # رسالة خطأ


def adverse_event_summary(term: str, timeout: int = 20) -> dict:
    """يعيد عدد التقارير عن الأحداث الضائرة المرتبطة بدواء معيّن (اختياري)."""
    try:  # تغليف للأمان
        params = {"search": f'patient.drug.medicinalproduct:"{term}"', "limit": 1}  # البحث
        resp = requests.get(DRUG_EVENT_URL, params=params, timeout=timeout)  # الطلب
        resp.raise_for_status()  # التحقق
        meta = resp.json().get("meta", {}).get("results", {})  # بيانات وصفية
        return {"drug": term, "total_reports": meta.get("total", 0)}  # العدد الكلي
    except Exception:  # عند الخطأ
        return {"drug": term, "total_reports": None}  # غير متاح


def _first(values, limit: int) -> str:
    """يأخذ أول عنصر من قائمة نصوص ويقصّه إلى طول محدّد."""
    if not values:  # فارغة
        return ""  # أعد نصاً فارغاً
    text = " ".join(values) if isinstance(values, list) else str(values)  # دمج النصوص
    text = " ".join(text.split())  # تنظيف المسافات
    return text[:limit] + ("…" if len(text) > limit else "")  # القص مع علامة اختصار


if __name__ == "__main__":  # تجربة سريعة عند التشغيل المباشر
    print(drug_label_info("ceftriaxone"))  # مثال
