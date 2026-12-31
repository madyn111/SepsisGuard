# =============================================================================
#  مشروع SepsisGuard — نظام الإنذار المبكر لإنتان الدم
#  الملف: web/routes.py
#  الوظيفة: كل صفحات الواجهة: تسجيل الدخول/التسجيل، لوحة المعلومات، سجل المرضى،
#           تسجيل مريض وتحليله وحفظ النتيجة، طابور الفرز، التقارير، الإدارة والتدقيق.
# =============================================================================

from __future__ import annotations  # توقيعات أنواع حديثة

import csv  # تصدير CSV
import io  # مخزن نصي مؤقت
from typing import Any  # أنواع
from urllib.parse import quote  # ترميز الرسائل العربية داخل الروابط

from fastapi import APIRouter, Depends, HTTPException, Request, status  # أدوات FastAPI
from fastapi.responses import RedirectResponse, Response  # أنواع الاستجابات

import service  # طبقة الخدمة (النماذج والتحليل)
from ml.config import SEX_OPTIONS  # خيارات الجنس

from . import charts, security, store  # الرسوم، الأمان، البيانات
from .deps import admin_required, current_user, staff_required  # التبعيات
from .templating import render  # دالة العرض

router = APIRouter()  # موجّه مسارات الواجهة

# -----------------------------------------------------------------------------
# أدوات مساعدة
# -----------------------------------------------------------------------------
DASH = "/"  # الصفحة الرئيسية


def redirect(url: str, msg: str = "", err: str = "") -> RedirectResponse:
    """يعيد توجيهاً (303) مع رسالة نجاح أو خطأ اختيارية في الرابط (مُرمَّزة للعربية)."""
    sep = "&" if "?" in url else "?"  # فاصل الاستعلام
    if msg:  # رسالة نجاح
        url += sep + "m=" + quote(msg)
        sep = "&"
    if err:  # رسالة خطأ
        url += sep + "e=" + quote(err)
    return RedirectResponse(url=url, status_code=status.HTTP_303_SEE_OTHER)  # التوجيه


def _parse_patient_form(form) -> tuple[dict, list[str]]:
    """يقرأ حقول الإدخال من النموذج ويتحقق من صحتها ونطاقها."""
    patient: dict[str, Any] = {}  # القيم
    errors: list[str] = []  # الأخطاء
    for key, spec in service.INPUT_SPECS.items():  # المرور على الحقول المتوقعة
        raw = form.get(key)  # القيمة الخام
        if raw is None or str(raw).strip() == "":  # فارغ
            if key == "MAP":  # متوسط الضغط اختياري (يُحسب آلياً)
                patient[key] = float("nan")
                continue
            errors.append(f"الحقل «{spec['label']}» مطلوب")  # حقل إلزامي
            continue
        try:  # تحويل رقمي
            value = float(raw)
        except (TypeError, ValueError):  # غير رقمي
            errors.append(f"قيمة غير صالحة في «{spec['label']}»")
            continue
        if value < spec["min"] or value > spec["max"]:  # خارج النطاق
            errors.append(f"«{spec['label']}» خارج النطاق ({spec['min']}–{spec['max']})")
            continue
        patient[key] = value  # القيمة الصحيحة
    if "Sex" in patient:  # الجنس عدد صحيح
        patient["Sex"] = int(patient["Sex"])
    return patient, errors  # النتيجة


def _guard_patient(user: dict, patient_id: int) -> dict:
    """يتأكد أن المستخدم يملك حق الوصول لملف المريض (المريض يرى ملفه فقط)."""
    patient = store.get_patient(patient_id)  # جلب الملف
    if not patient:  # غير موجود
        raise HTTPException(status_code=404, detail="ملف المريض غير موجود")
    if user["role"] == "patient" and patient.get("user_id") != user["id"]:  # مريض آخر
        raise HTTPException(status_code=403, detail="لا تملك صلاحية الوصول لهذا الملف")
    return patient  # مسموح


# -----------------------------------------------------------------------------
# 1) المصادقة: دخول / تسجيل / خروج
# -----------------------------------------------------------------------------
@router.get("/login")
async def login_page(request: Request):
    """صفحة تسجيل الدخول (تُعيد المستخدم للوحة إن كان مسجّلاً)."""
    if request.state.user:  # مسجّل مسبقاً
        return redirect(DASH)
    return render(request, "login.html", active="login",
                  needs_setup=store.count_active_admins() == 0)  # العرض


# -----------------------------------------------------------------------------
# 1.b) الإعداد الأولي: إنشاء مدير النظام
# -----------------------------------------------------------------------------
@router.get("/setup")
async def setup_page(request: Request):
    """صفحة إنشاء مدير النظام — تُطلب عند أول تشغيل (لا يوجد أي مدير بعد)."""
    if store.count_active_admins() > 0:  # يوجد مدير بالفعل
        return redirect("/login", err="يوجد مدير نظام بالفعل — سجّل الدخول بحسابك")
    return render(request, "setup.html", active="setup")


@router.post("/setup")
async def setup_submit(request: Request):
    """ينشئ أول حساب مدير نظام ويسجّله الدخول مباشرة."""
    if store.count_active_admins() > 0:  # منع الإنشاء المكرر
        return redirect("/login", err="يوجد مدير نظام بالفعل")
    form = await request.form()  # النموذج
    username = str(form.get("username", "")).strip()  # اسم الدخول
    password = str(form.get("password", ""))  # كلمة المرور
    confirm = str(form.get("confirm", ""))  # التأكيد
    full_name = str(form.get("full_name", "")).strip()  # الاسم الكامل
    phone = str(form.get("phone", "")).strip()  # الجوال
    if len(username) < 3:  # اسم قصير
        return redirect("/setup", err="اسم المستخدم يجب أن يكون 3 أحرف على الأقل")
    if len(password) < 8:  # كلمة مرور قصيرة (المدير يريد حماية أقوى)
        return redirect("/setup", err="كلمة مرور المدير يجب أن تكون 8 أحرف على الأقل")
    if password != confirm:  # عدم تطابق
        return redirect("/setup", err="كلمتا المرور غير متطابقتين")
    if not full_name:  # اسم فارغ
        return redirect("/setup", err="الاسم الكامل مطلوب")
    if store.username_taken(username):  # اسم محجوز
        return redirect("/setup", err="اسم المستخدم مستخدم مسبقاً")
    user_id = store.create_user(username, password, full_name, "admin", phone)  # إنشاء المدير
    store.log_audit({"id": user_id, "username": username}, "setup_admin", f"user:{user_id}",
                    "إنشاء حساب مدير النظام الأول")  # تدقيق
    response = redirect(DASH, msg="تم إنشاء حساب مدير النظام — مرحباً بك 👑")
    response.set_cookie(  # تسجيل الدخول مباشرة
        security.SESSION_COOKIE, security.make_session(user_id, "admin"),
        max_age=security.SESSION_MAX_AGE, httponly=True, samesite="lax",
        secure=security.COOKIE_SECURE,
    )
    return response  # الإرجاع


@router.post("/login")
async def login_submit(request: Request):
    """يتحقق من بيانات الدخول ويضبط كوكي الجلسة."""
    form = await request.form()  # قراءة النموذج
    username = str(form.get("username", "")).strip()  # اسم المستخدم
    password = str(form.get("password", ""))  # كلمة المرور
    user = store.get_user_by_username(username)  # جلب المستخدم
    if not user or not security.verify_password(password, user["password_hash"]):  # بيانات خاطئة
        store.log_audit(None, "login_failed", username, "كلمة مرور أو اسم خاطئ")
        return redirect("/login", err="اسم المستخدم أو كلمة المرور غير صحيحة")
    if not user["is_active"]:  # حساب موقوف
        return redirect("/login", err="هذا الحساب موقوف — راجع مدير النظام")
    store.log_audit(user, "login", user["username"], "تسجيل دخول ناجح")  # تدقيق
    response = redirect(DASH, msg=f"مرحباً {user['full_name']} 👋")  # استجابة
    response.set_cookie(  # ضبط الجلسة
        security.SESSION_COOKIE, security.make_session(user["id"], user["role"]),
        max_age=security.SESSION_MAX_AGE, httponly=True, samesite="lax",
        secure=security.COOKIE_SECURE,
    )
    return response  # الإرجاع


@router.get("/logout")
async def logout(request: Request):
    """ينهي الجلسة ويعيد المستخدم لصفحة الدخول."""
    user = request.state.user  # المستخدم الحالي
    if user:  # تدقيق
        store.log_audit(user, "logout", user["username"], "تسجيل خروج")
    response = redirect("/login", msg="تم تسجيل الخروج بنجاح")  # التوجيه
    response.delete_cookie(security.SESSION_COOKIE)  # حذف الكوكي
    return response  # الإرجاع


@router.get("/register")
async def register_page(request: Request):
    """صفحة تسجيل حساب مريض جديد (تسجيل ذاتي)."""
    if request.state.user:  # مسجّل مسبقاً
        return redirect(DASH)
    return render(request, "register.html", active="register", sex_options=SEX_OPTIONS)


@router.post("/register")
async def register_submit(request: Request):
    """ينشئ حساب مريض + ملف مريض مرتبط به، ثم يسجّله الدخول مباشرة."""
    form = await request.form()  # قراءة النموذج
    username = str(form.get("username", "")).strip()  # اسم المستخدم
    password = str(form.get("password", ""))  # كلمة المرور
    confirm = str(form.get("confirm", ""))  # تأكيد كلمة المرور
    full_name = str(form.get("full_name", "")).strip()  # الاسم الكامل
    national_id = str(form.get("national_id", "")).strip()  # الرقم الوطني
    phone = str(form.get("phone", "")).strip()  # الجوال
    age_raw = str(form.get("age", "")).strip()  # العمر
    sex_raw = str(form.get("sex", "0")).strip()  # الجنس

    # التحقق من المدخلات
    if len(username) < 3:  # اسم قصير
        return redirect("/register", err="اسم المستخدم يجب أن يكون 3 أحرف على الأقل")
    if len(password) < 6:  # كلمة مرور قصيرة
        return redirect("/register", err="كلمة المرور يجب أن تكون 6 أحرف على الأقل")
    if password != confirm:  # عدم تطابق
        return redirect("/register", err="كلمتا المرور غير متطابقتين")
    if not full_name:  # اسم فارغ
        return redirect("/register", err="الاسم الكامل مطلوب")
    if store.get_user_by_username(username):  # اسم محجوز
        return redirect("/register", err="اسم المستخدم مستخدم مسبقاً")

    age = float(age_raw) if age_raw.replace(".", "", 1).isdigit() else None  # العمر
    sex = int(sex_raw) if sex_raw in ("0", "1") else None  # الجنس

    user_id = store.create_user(username, password, full_name, "patient", phone)  # إنشاء الحساب
    patient_id = store.create_patient(  # إنشاء ملف المريض
        full_name=full_name, national_id=national_id, age=age, sex=sex,
        phone=phone, notes="تسجيل ذاتي", user_id=user_id, created_by=user_id,
    )
    store.link_patient_user(patient_id, user_id)  # ربط الملف بالحساب
    store.log_audit({"id": user_id, "username": username}, "register", f"patient:{patient_id}",
                    "تسجيل حساب مريض جديد")

    response = redirect(f"/patients/{patient_id}", msg="تم إنشاء حسابك وملفك الطبي بنجاح 🎉")
    response.set_cookie(  # تسجيل الدخول مباشرة
        security.SESSION_COOKIE, security.make_session(user_id, "patient"),
        max_age=security.SESSION_MAX_AGE, httponly=True, samesite="lax",
        secure=security.COOKIE_SECURE,
    )
    return response  # الإرجاع


# -----------------------------------------------------------------------------
# 2) لوحة المعلومات
# -----------------------------------------------------------------------------
@router.get("/")
async def dashboard(request: Request, user: dict = Depends(current_user)):
    """لوحة المعلومات: إحصاءات + طابور الفرز + أحدث الحالات (أو ملخص المريض)."""
    if user["role"] == "patient":  # واجهة المريض
        patient = store.get_patient_by_user(user["id"])  # ملفه
        cases = store.list_cases(patient["id"]) if patient else []  # حالاته
        return render(request, "dashboard.html", active="dash", patient=patient, cases=cases,
                      stats=store.dashboard_stats(), chart=charts.risk_line_chart(store.risk_series(patient["id"])) if patient else "",
                      patient_view=True)
    stats = store.dashboard_stats()  # الإحصاءات
    return render(  # لوحة الطاقم
        request, "dashboard.html", active="dash",
        stats=stats,
        triage=store.triage_queue(8),  # طابور الفرز
        recent=store.recent_cases(8),  # أحدث الحالات
        distribution=charts.distribution_bars(stats["distribution"], stats["cases"]),
        patient_view=False,
    )


@router.get("/triage")
async def triage(request: Request, user: dict = Depends(staff_required)):
    """طابور الفرز الكامل: الحالات مرتّبة من الأخطر إلى الأقل."""
    return render(request, "triage.html", active="triage",
                  queue=store.triage_queue(100))


# -----------------------------------------------------------------------------
# 3) المرضى
# -----------------------------------------------------------------------------
@router.get("/patients")
async def patients_list(request: Request, user: dict = Depends(current_user), q: str = ""):
    """قائمة المرضى مع بحث وفرز، أو ملف المريض نفسه إن كان الدور «مريض»."""
    if user["role"] == "patient":  # المريض يرى ملفه فقط
        patient = store.get_patient_by_user(user["id"])  # ملفه
        if not patient:  # بلا ملف
            return render(request, "patients.html", active="patients", rows=[], q="", patient_view=True)
        return redirect(f"/patients/{patient['id']}")
    return render(request, "patients.html", active="patients",
                  rows=store.list_patients(q), q=q, patient_view=False)


@router.get("/patients/new")
async def patient_new(request: Request, user: dict = Depends(staff_required)):
    """نموذج تسجيل مريض جديد (للطبيب/الممرض/المدير)."""
    return render(request, "patient_new.html", active="patients", sex_options=SEX_OPTIONS)


@router.post("/patients/new")
async def patient_new_submit(request: Request, user: dict = Depends(staff_required)):
    """ينشئ ملف مريض جديد."""
    form = await request.form()  # قراءة النموذج
    full_name = str(form.get("full_name", "")).strip()  # الاسم
    if not full_name:  # اسم فارغ
        return redirect("/patients/new", err="اسم المريض مطلوب")
    age_raw = str(form.get("age", "")).strip()  # العمر
    sex_raw = str(form.get("sex", "0")).strip()  # الجنس
    patient_id = store.create_patient(  # الإنشاء
        full_name=full_name,
        national_id=str(form.get("national_id", "")).strip(),
        age=float(age_raw) if age_raw else None,
        sex=int(sex_raw) if sex_raw in ("0", "1") else None,
        phone=str(form.get("phone", "")).strip(),
        notes=str(form.get("notes", "")).strip(),
        created_by=user["id"],
    )
    store.log_audit(user, "patient_create", f"patient:{patient_id}", full_name)  # تدقيق
    return redirect(f"/patients/{patient_id}/analyze", msg=f"تم تسجيل المريض «{full_name}» — أدخل القياسات الآن")


@router.get("/patients/{patient_id}")
async def patient_detail(request: Request, patient_id: int, user: dict = Depends(current_user)):
    """ملف المريض: بياناته + مخطط تطوّر الخطر + كل حالاته المحفوظة."""
    patient = _guard_patient(user, patient_id)  # التحقق من الصلاحية
    cases = store.list_cases(patient_id)  # الحالات
    series = store.risk_series(patient_id)  # السلسلة الزمنية
    return render(  # العرض
        request, "patient_detail.html", active="patients",
        patient=patient, cases=cases, chart=charts.risk_line_chart(series),
        latest=cases[0] if cases else None, can_edit=user["role"] in store.STAFF_ROLES,
    )


@router.post("/patients/{patient_id}/delete")
async def patient_delete(request: Request, patient_id: int,
                         user: dict = Depends(staff_required)):
    """يحذف ملف مريض (الطبيب/المدير فقط — الممرض ممنوع)."""
    if user["role"] == "nurse":  # الممرض لا يحذف
        return redirect(f"/patients/{patient_id}", err="الممرض لا يملك صلاحية الحذف")
    patient = store.get_patient(patient_id)  # الملف
    store.delete_patient(patient_id)  # الحذف
    store.log_audit(user, "patient_delete", f"patient:{patient_id}",
                    patient["full_name"] if patient else "")  # تدقيق
    return redirect("/patients", msg="تم حذف ملف المريض وكل حالاته")


# -----------------------------------------------------------------------------
# 4) التحليل وحفظ الحالة
# -----------------------------------------------------------------------------
@router.get("/patients/{patient_id}/analyze")
async def analyze_form(request: Request, patient_id: int, user: dict = Depends(staff_required)):
    """نموذج إدخال القياسات لمريض محدد."""
    patient = store.get_patient(patient_id)  # الملف
    if not patient:  # غير موجود
        raise HTTPException(status_code=404, detail="ملف المريض غير موجود")
    defaults = {k: s["default"] for k, s in service.INPUT_SPECS.items()}  # قيم افتراضية
    if patient.get("age") is not None:  # عمر المريض
        defaults["Age"] = patient["age"]
    if patient.get("sex") is not None:  # جنس المريض
        defaults["Sex"] = patient["sex"]
    return render(request, "analyze.html", active="patients", patient=patient,
                  specs=service.INPUT_SPECS, groups=service.FIELD_GROUPS,
                  defaults=defaults, sex_options=SEX_OPTIONS)


@router.post("/patients/{patient_id}/analyze")
async def analyze_submit(request: Request, patient_id: int,
                         user: dict = Depends(staff_required)):
    """يشغّل الوكيل الكامل على القياسات، يحفظ النتيجة، ثم يعرض صفحة الحالة."""
    patient = store.get_patient(patient_id)  # الملف
    if not patient:  # غير موجود
        raise HTTPException(status_code=404, detail="ملف المريض غير موجود")
    form = await request.form()  # النموذج
    payload, errors = _parse_patient_form(form)  # القراءة والتحقق
    if errors:  # أخطاء إدخال
        return redirect(f"/patients/{patient_id}/analyze", err=" · ".join(errors[:3]))
    use_pubmed = str(form.get("use_pubmed", "1")) == "1"  # خيار البحث العلمي
    try:  # تشغيل الوكيل
        result = service.run_agent(payload, use_pubmed=use_pubmed)
    except Exception as exc:  # فشل
        return redirect(f"/patients/{patient_id}/analyze", err=f"تعذّر التحليل: {exc}")
    case_id = store.add_case(patient_id, payload, result, user["id"])  # حفظ الحالة
    store.log_audit(user, "case_create", f"case:{case_id}",
                    f"{patient['full_name']} — {result['probability']*100:.1f}%")  # تدقيق
    return redirect(f"/cases/{case_id}", msg="تم التحليل وحفظ النتيجة في ملف المريض ✅")


@router.get("/cases/{case_id}")
async def case_detail(request: Request, case_id: int, user: dict = Depends(current_user)):
    """صفحة الحالة: النتيجة الكاملة (احتمال، أسباب SHAP، ملاحظات، أدلة، تقرير)."""
    case = store.get_case(case_id)  # الحالة
    if not case:  # غير موجودة
        raise HTTPException(status_code=404, detail="الحالة غير موجودة")
    patient = _guard_patient(user, case["patient_id"])  # التحقق من الصلاحية
    return render(request, "case_detail.html", active="patients",
                  case=case, patient=patient, result=case["result"],
                  payload=case["payload"], specs=service.INPUT_SPECS,
                  risk_color=charts.risk_color(case["risk_level"]))


@router.get("/cases/{case_id}/print")
async def case_print(request: Request, case_id: int, user: dict = Depends(current_user)):
    """نسخة قابلة للطباعة (تُحفظ كـ PDF من المتصفح) لتقرير الحالة."""
    case = store.get_case(case_id)  # الحالة
    if not case:  # غير موجودة
        raise HTTPException(status_code=404, detail="الحالة غير موجودة")
    patient = _guard_patient(user, case["patient_id"])  # الصلاحية
    return render(request, "print_report.html", case=case, patient=patient,
                  result=case["result"], payload=case["payload"], specs=service.INPUT_SPECS,
                  user=user)


@router.get("/cases/{case_id}/csv")
async def case_csv(case_id: int, user: dict = Depends(current_user)):
    """يصدّر بيانات الحالة ونتيجتها كملف CSV."""
    case = store.get_case(case_id)  # الحالة
    if not case:  # غير موجودة
        raise HTTPException(status_code=404, detail="الحالة غير موجودة")
    patient = _guard_patient(user, case["patient_id"])  # الصلاحية
    buf = io.StringIO()  # المخزن
    writer = csv.writer(buf)  # الكاتب
    writer.writerow(["المريض", patient["full_name"], "الرمز", patient["code"], "التاريخ", case["created_at"]])  # رأس
    writer.writerow([])  # سطر فارغ
    writer.writerow(["المؤشر", "القيمة", "الوحدة"])  # رأس القياسات
    for key, value in case["payload"].items():  # القياسات
        spec = service.INPUT_SPECS.get(key, {})  # الوصف
        writer.writerow([spec.get("label", key), value, spec.get("unit", "")])
    writer.writerow([])  # سطر فارغ
    writer.writerow(["الاحتمال", case["probability"], "المستوى", case["risk_level"]])  # النتيجة
    writer.writerow(["الأسباب"])  # قسم الأسباب
    for reason in case["result"].get("reasons", []):  # الأسباب
        writer.writerow([reason])
    data = "\ufeff" + buf.getvalue()  # BOM لدعم العربية في Excel
    return Response(content=data, media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="case-{case_id}.csv"'})


@router.get("/patients/{patient_id}/csv")
async def patient_csv(patient_id: int, user: dict = Depends(current_user)):
    """يصدّر كل حالات مريض كملف CSV."""
    patient = _guard_patient(user, patient_id)  # الصلاحية
    cases = store.list_cases(patient_id)  # الحالات
    buf = io.StringIO()  # المخزن
    writer = csv.writer(buf)  # الكاتب
    writer.writerow(["المريض", patient["full_name"], "الرمز", patient["code"]])  # رأس
    writer.writerow(["#", "التاريخ", "الاحتمال %", "المستوى", "التنبؤ", "أهم الأسباب"])  # رأس الأعمدة
    for i, case in enumerate(reversed(cases), start=1):  # الأقدم للأحدث
        reasons = " | ".join(case["result"].get("reasons", [])[:3])  # أهم الأسباب
        writer.writerow([i, case["created_at"], round(case["probability"] * 100, 1),
                         case["risk_level"], "إنتان" if case["prediction"] else "لا إنتان", reasons])
    data = "\ufeff" + buf.getvalue()  # BOM
    return Response(content=data, media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{patient["code"]}.csv"'})


# -----------------------------------------------------------------------------
# 5) التحليل السريع (الصفحة القديمة) والإعدادات
# -----------------------------------------------------------------------------
@router.get("/quick")
async def quick(request: Request, user: dict = Depends(staff_required)):
    """التحليل السريع بلا حفظ (نفس الواجهة الأولى) للمقارنة الفورية بين النماذج."""
    return render(request, "index.html", active="quick",
                  specs=service.INPUT_SPECS, groups=service.FIELD_GROUPS,
                  models=service.MODEL_ROWS, best_key=service.BEST_KEY,
                  best_name=service.METADATA["models"][service.BEST_KEY]["name"],
                  sex_options=SEX_OPTIONS, dataset=service.METADATA["dataset"])


@router.get("/settings")
async def settings_page(request: Request, user: dict = Depends(current_user)):
    """صفحة الحساب: تغيير كلمة المرور."""
    patient = store.get_patient_by_user(user["id"]) if user["role"] == "patient" else None  # ملف المريض
    return render(request, "settings.html", active="settings", patient=patient)


@router.post("/settings/password")
async def settings_password(request: Request, user: dict = Depends(current_user)):
    """يغيّر كلمة مرور المستخدم الحالي بعد التحقق من القديمة."""
    form = await request.form()  # النموذج
    old = str(form.get("old", ""))  # القديمة
    new = str(form.get("new", ""))  # الجديدة
    confirm = str(form.get("confirm", ""))  # التأكيد
    if not security.verify_password(old, user["password_hash"]):  # قديمة خاطئة
        return redirect("/settings", err="كلمة المرور الحالية غير صحيحة")
    if len(new) < 6:  # جديدة قصيرة
        return redirect("/settings", err="كلمة المرور الجديدة يجب أن تكون 6 أحرف على الأقل")
    if new != confirm:  # عدم تطابق
        return redirect("/settings", err="كلمتا المرور الجديدتان غير متطابقتين")
    store.set_password(user["id"], new)  # الحفظ
    store.log_audit(user, "password_change", user["username"], "تغيير كلمة المرور")  # تدقيق
    return redirect("/settings", msg="تم تغيير كلمة المرور بنجاح 🔒")


# -----------------------------------------------------------------------------
# 6) الإدارة: المستخدمون وسجل التدقيق
# -----------------------------------------------------------------------------
@router.get("/admin/users")
async def admin_users(request: Request, user: dict = Depends(admin_required)):
    """إدارة المستخدمين (مدير النظام فقط)."""
    return render(request, "admin_users.html", active="users",
                  users=store.list_users())


@router.get("/admin/users/new")
async def admin_user_new_choose(request: Request, user: dict = Depends(admin_required)):
    """اختيار نوع الحساب الجديد (صفحة لكل دور)."""
    return render(request, "admin_user_new.html", active="users")


@router.get("/admin/users/new/{role}")
async def admin_user_new_form(request: Request, role: str, user: dict = Depends(admin_required)):
    """صفحة إنشاء حساب مخصّصة لدور واحد (طبيب/ممرض/مريض/مدير نظام)."""
    if role not in store.ROLES:  # دور غير معروف
        raise HTTPException(status_code=404, detail="دور غير معروف")
    return render(request, "admin_user_new_role.html", active="users",
                  role=role, role_label=store.ROLES[role], sex_options=SEX_OPTIONS)


@router.post("/admin/users/new/{role}")
async def admin_user_new_submit(request: Request, role: str, user: dict = Depends(admin_required)):
    """ينشئ حساباً بدور محدد (وللمريض: ملف طبي مرتبط بحسابه)."""
    if role not in store.ROLES:  # دور غير معروف
        return redirect("/admin/users/new", err="دور غير معروف")
    form = await request.form()  # النموذج
    full_name = str(form.get("full_name", "")).strip()  # الاسم الكامل
    username = str(form.get("username", "")).strip()  # اسم الدخول
    password = str(form.get("password", ""))  # كلمة المرور
    confirm = str(form.get("confirm", ""))  # التأكيد
    phone = str(form.get("phone", "")).strip()  # الجوال
    specialty = str(form.get("specialty", "")).strip()  # التخصص/القسم
    back = f"/admin/users/new/{role}"  # صفحة الرجوع عند الخطأ
    min_len = 8 if role == "admin" else 6  # المدير يحتاج كلمة مرور أقوى

    if not full_name:  # اسم فارغ
        return redirect(back, err="الاسم الكامل مطلوب")
    if len(username) < 3:  # اسم قصير
        return redirect(back, err="اسم المستخدم يجب أن يكون 3 أحرف على الأقل")
    if len(password) < min_len:  # كلمة مرور قصيرة
        return redirect(back, err=f"كلمة المرور يجب أن تكون {min_len} أحرف على الأقل")
    if password != confirm:  # عدم تطابق
        return redirect(back, err="كلمتا المرور غير متطابقتين")
    if store.username_taken(username):  # اسم محجوز
        return redirect(back, err="اسم المستخدم مستخدم مسبقاً")

    new_id = store.create_user(username, password, full_name, role, phone, specialty)  # الإنشاء
    if role == "patient":  # إنشاء ملف طبي مرتبط بالحساب
        age_raw = str(form.get("age", "")).strip()  # العمر
        sex_raw = str(form.get("sex", "0")).strip()  # الجنس
        pid = store.create_patient(  # الملف
            full_name=full_name,
            national_id=str(form.get("national_id", "")).strip(),
            age=float(age_raw) if age_raw else None,
            sex=int(sex_raw) if sex_raw in ("0", "1") else None,
            phone=phone, notes="حساب أُنشئ من إدارة النظام",
            user_id=new_id, created_by=user["id"],
        )
        store.link_patient_user(pid, new_id)  # الربط
    store.log_audit(user, "user_create", f"user:{new_id}",
                    f"{username} ({store.ROLES[role]})")  # تدقيق
    return redirect("/admin/users", msg=f"تم إنشاء حساب {store.ROLES[role]} «{full_name}» ✅")


@router.post("/admin/users/{user_id}/edit")
async def admin_user_edit(request: Request, user_id: int, user: dict = Depends(admin_required)):
    """يحفظ تعديلات بيانات مستخدم (الاسم، اسم الدخول، الجوال، الدور، الحالة، كلمة المرور)."""
    target = store.get_user(user_id)  # المستخدم الهدف
    if not target:  # غير موجود
        return redirect("/admin/users", err="المستخدم غير موجود")
    form = await request.form()  # النموذج
    full_name = str(form.get("full_name", "")).strip()  # الاسم الكامل
    username = str(form.get("username", "")).strip()  # اسم الدخول
    phone = str(form.get("phone", "")).strip()  # الجوال
    specialty = str(form.get("specialty", "")).strip()  # التخصص/القسم
    role = str(form.get("role", target["role"]))  # الدور
    is_active = str(form.get("is_active", "")) == "1"  # الحالة
    new_password = str(form.get("password", ""))  # كلمة مرور جديدة (اختيارية)

    if not full_name or len(username) < 3:  # تحقق
        return redirect(f"/admin/users/{user_id}", err="أكمل الاسم واسم المستخدم (3 أحرف على الأقل)")
    if role not in store.ROLES:  # دور غير معروف
        return redirect(f"/admin/users/{user_id}", err="دور غير معروف")
    if store.username_taken(username, exclude_id=user_id):  # اسم محجوز
        return redirect(f"/admin/users/{user_id}", err="اسم المستخدم مستخدم من حساب آخر")

    # حماية: لا يوقف المدير حسابه ولا يزيل دور المدير عن نفسه (حتى لا يُقفل النظام)
    if user_id == user["id"]:
        if not is_active:  # إيقاف الذات
            return redirect(f"/admin/users/{user_id}", err="لا يمكنك إيقاف حسابك الحالي")
        if role != "admin":  # تغيير دور الذات
            return redirect(f"/admin/users/{user_id}", err="لا يمكنك تغيير دور حسابك الحالي")
    # حماية: لا يجعل آخر مدير نشط غير نشط
    if target["role"] == "admin" and (role != "admin" or not is_active) \
            and store.count_active_admins() <= 1:
        return redirect(f"/admin/users/{user_id}", err="لا يمكن إلغاء آخر مدير نظام نشط")

    store.update_user(user_id, full_name, username, phone, role, is_active, specialty)  # الحفظ
    if new_password:  # تغيير كلمة المرور إن أُدخلت
        if len(new_password) < 6:  # قصيرة
            return redirect(f"/admin/users/{user_id}", err="كلمة المرور يجب أن تكون 6 أحرف على الأقل")
        store.set_password(user_id, new_password)
    store.log_audit(user, "user_edit", f"user:{user_id}",
                    f"{username} ({store.ROLES[role]})")  # تدقيق
    return redirect("/admin/users", msg=f"تم حفظ تعديلات «{full_name}»")


@router.get("/admin/users/{user_id}")
async def admin_user_page(request: Request, user_id: int, user: dict = Depends(admin_required)):
    """صفحة تعديل بيانات مستخدم (كل شيء: الاسم، الدور، الحالة، كلمة المرور)."""
    target = store.get_user(user_id)  # المستخدم
    if not target:  # غير موجود
        raise HTTPException(status_code=404, detail="المستخدم غير موجود")
    patient = store.get_patient_by_user(user_id)  # ملفه الطبي إن كان مريضاً
    return render(request, "admin_user_edit.html", active="users",
                  target=target, patient=patient)


@router.post("/admin/users/{user_id}/action")
async def admin_user_action(request: Request, user_id: int, user: dict = Depends(admin_required)):
    """إجراءات على مستخدم: تفعيل/إيقاف، تغيير الدور، إعادة تعيين كلمة المرور، حذف."""
    form = await request.form()  # النموذج
    action = str(form.get("action", ""))  # الإجراء
    target = store.get_user(user_id)  # المستخدم الهدف
    if not target:  # غير موجود
        return redirect("/admin/users", err="المستخدم غير موجود")
    is_self = target["id"] == user["id"]  # هل هو حسابك؟
    if is_self and action in ("toggle", "delete"):  # حماية الذات
        return redirect("/admin/users", err="لا يمكنك إيقاف أو حذف حسابك الحالي")
    if is_self and action == "role":  # حماية الذات
        return redirect("/admin/users", err="لا يمكنك تغيير دور حسابك الحالي")
    if target["role"] == "admin" and action in ("toggle", "role") \
            and store.count_active_admins() <= 1:  # حماية آخر مدير نشط
        return redirect("/admin/users", err="لا يمكن إلغاء آخر مدير نظام نشط")
    if action == "toggle":  # تفعيل/إيقاف
        store.set_user_active(user_id, not bool(target["is_active"]))
        store.log_audit(user, "user_toggle", f"user:{user_id}", "تغيير حالة الحساب")
        return redirect("/admin/users", msg="تم تحديث حالة الحساب")
    if action == "role":  # تغيير الدور
        role = str(form.get("role", ""))  # الدور الجديد
        if role in store.ROLES:  # صالح
            store.set_user_role(user_id, role)
            store.log_audit(user, "user_role", f"user:{user_id}", f"الدور الجديد: {store.ROLES[role]}")
        return redirect("/admin/users", msg="تم تغيير الدور")
    if action == "password":  # إعادة تعيين كلمة المرور
        new_password = str(form.get("password", ""))  # الجديدة
        if len(new_password) < 6:  # قصيرة
            return redirect("/admin/users", err="كلمة المرور يجب أن تكون 6 أحرف على الأقل")
        store.set_password(user_id, new_password)
        store.log_audit(user, "user_password", f"user:{user_id}", "إعادة تعيين كلمة المرور")
        return redirect("/admin/users", msg=f"تم تعيين كلمة مرور جديدة لـ «{target['username']}»")
    if action == "delete":  # الحذف
        store.delete_user(user_id)
        store.log_audit(user, "user_delete", f"user:{user_id}", target["username"])
        return redirect("/admin/users", msg="تم حذف الحساب")
    return redirect("/admin/users", err="إجراء غير معروف")


@router.get("/admin/audit")
async def admin_audit(request: Request, user: dict = Depends(admin_required)):
    """سجل التدقيق: من فعل ماذا ومتى، مع إمكانية حذف عمليات أو السجل كاملاً."""
    return render(request, "audit.html", active="audit",
                  rows=store.list_audit(300), total=store.count_audit())


@router.post("/admin/audit/delete")
async def audit_delete(request: Request, user: dict = Depends(admin_required)):
    """يحذف عملية واحدة أو عدة عمليات محددة من سجل التدقيق."""
    form = await request.form()  # النموذج
    ids = [int(v) for v in form.getlist("ids") if str(v).strip().isdigit()]  # المعرّفات المحددة
    if not ids:  # لم يُحدَّد شيء
        return redirect("/admin/audit", err="لم تحدّد أي عملية للحذف")
    removed = store.delete_audit_many(ids)  # الحذف
    store.log_audit(user, "audit_delete", "audit_log", f"حذف {removed} عملية")  # تسجيل العملية نفسها
    return redirect("/admin/audit", msg=f"تم حذف {removed} عملية من السجل 🗑️")


@router.post("/admin/audit/clear")
async def audit_clear(request: Request, user: dict = Depends(admin_required)):
    """يحذف سجل التدقيق بالكامل (تُسجَّل عملية الحذف نفسها لتبقى التتبّع)."""
    removed = store.clear_audit()  # الحذف الكامل
    store.log_audit(user, "audit_clear", "audit_log", f"حذف السجل كاملاً ({removed} عملية)")  # تسجيل
    return redirect("/admin/audit", msg=f"تم حذف كل السجل ({removed} عملية) 🧹")
