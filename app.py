# =============================================================================
#  مشروع SepsisGuard — نظام الإنذار المبكر لإنتان الدم
#  الملف: app.py — نقطة تشغيل الخدمة (FastAPI)
#
#  الفكرة:
#    1) عند التشغيل نحمّل النماذج المحفوظة في models/ (عبر service.py).
#    2) نركّب واجهة النظام الكاملة (تسجيل دخول، مرضى، حالات، إدارة) من web/routes.py.
#    3) نُبقي مسارات الـ API (تنبؤ + وكيل) متاحة للتجارب وتطبيق الجوال — بعد تسجيل الدخول.
#    4) الواجهة ترسل البيانات إلى /agent/analyze فيقوم الوكيل بـ:
#       النموذج -> نسبة الخطر -> تفسير SHAP -> بحث PubMed -> تقرير موثّق.
# =============================================================================

from __future__ import annotations  # توقيعات أنواع حديثة

import os  # لقراءة متغيّرات البيئة (PORT والمفتاح السري)
from pathlib import Path  # للمسارات
from typing import Any  # أنواع مرنة

from fastapi import Depends, FastAPI, HTTPException, Request  # أدوات الـ API
from fastapi.middleware.cors import CORSMiddleware  # للسماح للتطبيقات الخارجية
from fastapi.responses import HTMLResponse  # استجابة HTML
from fastapi.staticfiles import StaticFiles  # ملفات ثابتة (CSS/JS)
from pydantic import BaseModel, Field, field_validator  # للتحقق من المدخلات

import service  # طبقة الخدمة (النماذج + التحليل)
from ml.config import FEATURE_LABELS, FEATURE_UNITS, SEX_OPTIONS  # إعدادات مشتركة
from web import store  # طبقة البيانات (للتدقيق)
from web.deps import current_user, load_user  # تبعيات الجلسة والصلاحيات
from web.routes import router as web_router  # مسارات الواجهة الكاملة

BASE_DIR = Path(__file__).resolve().parent  # مجلد المشروع

# -----------------------------------------------------------------------------
# 1) إنشاء التطبيق
# -----------------------------------------------------------------------------
app = FastAPI(  # تطبيق الـ API + الواجهة
    title="SepsisGuard API",
    description="نظام الإنذار المبكر لإنتان الدم — تنبؤ + تفسير SHAP + وكيل PubMed",
    version="2.0.0",
)
app.add_middleware(  # السماح للتطبيقات الخارجية (مثل تطبيق الجوال) بالاتصال
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")  # الملفات الثابتة
app.include_router(web_router)  # صفحات النظام (دخول/مرضى/حالات/إدارة)


@app.middleware("http")  # وسيط: يجلب المستخدم الحالي من الجلسة لكل طلب
async def attach_user(request: Request, call_next):
    load_user(request)  # يضبط request.state.user (يستخدمه القالب والمسارات)
    return await call_next(request)


# -----------------------------------------------------------------------------
# 2) نموذج التحقق من بيانات المريض (Pydantic) — للـ API فقط
# -----------------------------------------------------------------------------
class PatientInput(BaseModel):
    """بيانات مريض واحدة قادمة من الواجهة أو تطبيق خارجي (علامات حيوية + تحاليل)."""

    model_name: str | None = Field(None, description="اسم النموذج المختار (اختياري)")
    Age: float = Field(..., ge=1, le=120, description="العمر بالسنوات")
    Sex: int = Field(..., ge=0, le=1, description="الجنس: 1 ذكر، 0 أنثى")
    HR: float = Field(..., ge=20, le=250, description="معدل ضربات القلب")
    O2Sat: float = Field(..., ge=50, le=100, description="تشبّع الأكسجين %")
    Temp: float = Field(..., ge=30, le=43, description="درجة الحرارة °C")
    SBP: float = Field(..., ge=40, le=260, description="الضغط الانقباضي")
    DBP: float = Field(..., ge=20, le=160, description="الضغط الانبساطي")
    MAP: float | None = Field(None, ge=20, le=200, description="متوسط الضغط (يُحسب إن لم يُدخل)")
    Resp: float = Field(..., ge=4, le=70, description="معدل التنفس")
    GCS: float = Field(..., ge=3, le=15, description="مقياس غلاسكو للوعي")
    WBC: float = Field(..., ge=0.1, le=80, description="كريات الدم البيضاء")
    Platelets: float = Field(..., ge=5, le=800, description="الصفائح الدموية")
    Creatinine: float = Field(..., ge=0.1, le=15, description="الكرياتينين")
    Lactate: float = Field(..., ge=0.1, le=30, description="اللاكتات")
    Bilirubin: float = Field(..., ge=0.1, le=40, description="البيليروبين")
    Glucose: float = Field(..., ge=20, le=700, description="سكر الدم")
    BUN: float = Field(..., ge=2, le=200, description="نيتروجين اليوريا")
    pH: float = Field(..., ge=6.5, le=7.8, description="الأس الهيدروجيني")
    CRP: float = Field(..., ge=0, le=600, description="البروتين التفاعلي C")
    Hct: float = Field(..., ge=10, le=70, description="الهيماتوكريت")

    @field_validator("model_name")  # التحقق من اسم النموذج إن أُرسل
    @classmethod
    def _check_model(cls, value: str | None) -> str | None:
        if value is not None and value not in service.MODELS:  # اسم غير معروف
            raise ValueError(f"النموذج غير معروف. المتاح: {', '.join(service.MODELS)}")
        return value  # القيمة صالحة

    def to_patient_dict(self) -> dict:  # تحويل المدخلات إلى قاموس للميزات
        data = self.model_dump(exclude={"model_name"})  # كل الحقول عدا اسم النموذج
        if data.get("MAP") is None:  # إن لم يُدخل متوسط الضغط
            data["MAP"] = float("nan")  # اتركه NaN لتحسبه هندسة الميزات
        return data  # القاموس


# -----------------------------------------------------------------------------
# 3) مسارات الـ API (محميّة بتسجيل الدخول)
# -----------------------------------------------------------------------------
@app.get("/health")  # فحص صحة الخدمة (عام)
async def health():
    return {"status": "ok", "loaded_models": list(service.MODELS.keys()),
            "best_model": service.BEST_KEY}  # الحالة


@app.get("/api/models")  # معلومات النماذج
async def list_models(user: dict = Depends(current_user)):
    return {"best_model": service.BEST_KEY, "models": service.METADATA["models"]}


@app.post("/predict")  # تنبؤ بنموذج محدد
def predict(patient: PatientInput, user: dict = Depends(current_user)):
    return service.predict_one(patient.model_name, patient.to_patient_dict())  # النتيجة


@app.post("/predict/all")  # تنبؤ بكل النماذج
def predict_all(patient: PatientInput, user: dict = Depends(current_user)):
    return service.predict_all(patient.to_patient_dict())  # النتائج


@app.post("/agent/analyze")  # ★ وكيل الأدلة الكامل (بلا حفظ — للتحليل السريع)
def agent_analyze(patient: PatientInput, use_pubmed: bool = True, use_openfda: bool = False,
                  user: dict = Depends(current_user)):
    """يشغّل الوكيل: تنبؤ + تفسير SHAP + بحث PubMed + تقرير استشاري موثّق."""
    try:  # نغلّف الأخطاء برسالة واضحة
        return service.run_agent(patient.to_patient_dict(), use_pubmed=use_pubmed, use_openfda=use_openfda)
    except Exception as exc:  # عند الخطأ
        raise HTTPException(status_code=500, detail=f"خطأ في الوكيل: {exc}")


# -----------------------------------------------------------------------------
# 4) التشغيل المباشر: python app.py
# -----------------------------------------------------------------------------
if __name__ == "__main__":  # عند التشغيل المباشر
    import uvicorn  # خادم الويب
    store.log_audit(None, "server_start", "app", "تشغيل الخادم")  # تدقيق الإقلاع
    host = os.environ.get("HOST", "127.0.0.1")  # المضيف (0.0.0.0 داخل الاستضافة)
    port = int(os.environ.get("PORT", "8000"))  # المنفذ (الاستضافات تعطيه عبر PORT)
    uvicorn.run("app:app", host=host, port=port, reload=False)  # تشغيل الخادم
