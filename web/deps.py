# =============================================================================
#  مشروع SepsisGuard — نظام الإنذار المبكر لإنتان الدم
#  الملف: web/deps.py
#  الوظيفة: تبعيات FastAPI للتحقق من الجلسة والصلاحيات (الأدوار).
#           current_user: يجلب المستخدم من كوكي الجلسة أو يعيد توجيهاً لتسجيل الدخول.
#           require_roles: يسمح بالدخول لأدوار محددة فقط.
# =============================================================================

from __future__ import annotations  # توقيعات أنواع حديثة

from fastapi import Depends, HTTPException, Request, status  # أدوات FastAPI
from urllib.parse import quote  # ترميز الرسالة العربية داخل ترويسة التوجيه

from . import security, store  # الأمان والبيانات


def load_user(request: Request) -> dict | None:
    """يقرأ كوكي الجلسة ويعيد المستخدم الحالي إن كان الحساب صالحاً ونشطاً."""
    token = request.cookies.get(security.SESSION_COOKIE)  # قيمة الكوكي
    payload = security.read_session(token)  # فك الجلسة
    if not payload:  # جلسة غير صالحة
        request.state.user = None  # لا مستخدم
        return None
    user = store.get_user(int(payload.get("uid", 0)))  # جلب المستخدم
    if not user or not user.get("is_active"):  # غير موجود أو موقوف
        request.state.user = None  # لا مستخدم
        return None
    request.state.user = user  # حفظه في حالة الطلب (تستخدمه دالة العرض)
    return user  # إرجاعه


def current_user(user: dict | None = Depends(load_user)) -> dict:
    """تبعية تُلزم تسجيل الدخول: تعيد المستخدم أو توجّه إلى صفحة الدخول."""
    if not user:  # غير مسجّل
        raise HTTPException(  # توجيه 303 إلى صفحة الدخول
            status_code=status.HTTP_303_SEE_OTHER,
            detail="يجب تسجيل الدخول",
            headers={"Location": "/login?e=" + quote("يجب تسجيل الدخول أولاً")},
        )
    return user  # المستخدم المسجّل


def require_roles(*roles: str):
    """تبعية مصنعية: تسمح فقط للمستخدمين بأحد الأدوار المحددة."""

    def _checker(user: dict = Depends(current_user)) -> dict:  # الفحص
        if user["role"] not in roles:  # دور غير مسموح
            raise HTTPException(  # منع الوصول
                status_code=status.HTTP_403_FORBIDDEN,
                detail="لا تملك صلاحية الوصول لهذه الصفحة",
            )
        return user  # مسموح

    return _checker  # إرجاع التبعية


# تبعيات جاهزة للاستخدام في المسارات
staff_required = require_roles(*store.STAFF_ROLES)  # طاقم (طبيب/ممرض/مدير)
admin_required = require_roles("admin")  # مدير النظام فقط
