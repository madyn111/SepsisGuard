# =============================================================================
#  مشروع SepsisGuard — نظام الإنذار المبكر لإنتان الدم
#  الملف: web/templating.py
#  الوظيفة: إعداد قوالب Jinja2 ودالة عرض موحّدة تمرّر القيم المشتركة
#           (المستخدم الحالي، رسائل التنبيه، السمة الفاتحة/الداكنة).
# =============================================================================

from __future__ import annotations  # توقيعات أنواع حديثة

from pathlib import Path  # المسارات
from typing import Any  # أنواع

from fastapi import Request  # نوع الطلب
from fastapi.templating import Jinja2Templates  # محرك القوالب

from . import charts, store  # طبقة البيانات والرسوم

ROOT = Path(__file__).resolve().parent.parent  # مجلد المشروع

templates = Jinja2Templates(directory=str(ROOT / "templates"))  # مجلد القوالب

# دوال ومرشّحات مساعدة متاحة داخل كل قالب
templates.env.globals["ROLES"] = store.ROLES  # أسماء الأدوار العربية
templates.env.filters["risk_color"] = charts.risk_color  # لون مستوى الخطورة من اسمه

# تحويل اسم مستوى الخطورة العربي إلى مفتاح لاتيني يُستخدم في أصناف CSS
RISK_SLUGS = {"منخفض": "low", "متوسط": "mid", "مرتفع": "high", "حرِج جداً": "crit"}
templates.env.filters["risk_slug"] = lambda level: RISK_SLUGS.get(level, "na")  # المرشّح


def render(request: Request, name: str, **context: Any):
    """يعرض قالباً مع تمرير القيم المشتركة تلقائياً (المستخدم، الرسائل)."""
    user = getattr(request.state, "user", None)  # المستخدم الحالي (يُضبط في التبعيات)
    context.setdefault("user", user)  # تمريره للقالب
    context.setdefault("msg", request.query_params.get("m", ""))  # رسالة نجاح من الرابط
    context.setdefault("err", request.query_params.get("e", ""))  # رسالة خطأ من الرابط
    context.setdefault("active", "")  # اسم الصفحة النشطة في الشريط
    return templates.TemplateResponse(request=request, name=name, context=context)  # العرض
