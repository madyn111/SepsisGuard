# =============================================================================
#  مشروع SepsisGuard — نظام الإنذار المبكر لإنتان الدم
#  الملف: web/store.py
#  الوظيفة: طبقة البيانات (SQLite) — المستخدمون، المرضى، الحالات المحفوظة، سجل التدقيق.
#           نستخدم sqlite3 من المكتبة القياسية: ملف واحد data/app.db بلا أي تنصيب.
# =============================================================================

from __future__ import annotations  # توقيعات أنواع حديثة

import json  # لتخزين نتائج الوكيل وحقول النماذج
import os  # لقراءة متغيّرات البيئة (حساب المدير عند النشر)
import sqlite3  # قاعدة البيانات
from contextlib import contextmanager  # مدير سياق للاتصال
from datetime import datetime  # الطوابع الزمنية
from pathlib import Path  # المسارات
from typing import Any, Iterator  # أنواع

from .security import hash_password  # تشفير كلمات المرور للبذور الأولية

# -----------------------------------------------------------------------------
# 1) المسارات والاتصال
# -----------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent  # مجلد المشروع
DATA_DIR = ROOT / "data"  # مجلد البيانات
DB_PATH = DATA_DIR / "app.db"  # ملف قاعدة البيانات

# الأدوار المتاحة في النظام وأسماؤها العربية
ROLES = {
    "admin": "مدير النظام",
    "doctor": "طبيب",
    "nurse": "ممرض/ممرضة",
    "patient": "مريض",
}

STAFF_ROLES = ("admin", "doctor", "nurse")  # الأدوار التي تدير المرضى والتحليل


def now_str() -> str:
    """الوقت الحالي بصيغة نصية موحّدة تُخزَّن في القاعدة."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    """يفتح اتصالاً بقاعدة البيانات مع صفوف على شكل قواميس، ويغلقه تلقائياً."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)  # تأكد من وجود المجلد
    conn = sqlite3.connect(DB_PATH, timeout=15)  # الاتصال
    conn.row_factory = sqlite3.Row  # الصفوف تُقرأ بالمفتاح
    conn.execute("PRAGMA foreign_keys = ON")  # تفعيل قيود المفاتيح الأجنبية
    try:  # تسليم الاتصال
        yield conn
        conn.commit()  # تثبيت التغييرات
    finally:  # الإغلاق دائماً
        conn.close()


# -----------------------------------------------------------------------------
# 2) إنشاء المخطط (Schema)
# -----------------------------------------------------------------------------
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    full_name     TEXT    NOT NULL,
    role          TEXT    NOT NULL,
    phone         TEXT,
    specialty     TEXT,
    is_active     INTEGER NOT NULL DEFAULT 1,
    created_at    TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS patients (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    code        TEXT    NOT NULL UNIQUE,
    full_name   TEXT    NOT NULL,
    national_id TEXT,
    age         REAL,
    sex         INTEGER,
    phone       TEXT,
    notes       TEXT,
    user_id     INTEGER REFERENCES users(id) ON DELETE SET NULL,
    created_by  INTEGER REFERENCES users(id) ON DELETE SET NULL,
    created_at  TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS cases (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id  INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    created_by  INTEGER REFERENCES users(id) ON DELETE SET NULL,
    created_at  TEXT    NOT NULL,
    payload     TEXT    NOT NULL,
    result      TEXT    NOT NULL,
    probability REAL    NOT NULL,
    prediction  INTEGER NOT NULL,
    risk_level  TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_log (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER,
    username   TEXT,
    action     TEXT NOT NULL,
    target     TEXT,
    detail     TEXT,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_cases_patient ON cases(patient_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_cases_created ON cases(created_at DESC);
"""


def init_db() -> None:
    """ينشئ الجداول إن لم تكن موجودة، يطبّق الترقيات، وينشئ المدير من البيئة إن طُلب.

    ملاحظة: **لا نزرع أي حساب تلقائياً** — لا مدير ولا طبيب ولا مريض.
    محليًا: أول حساب (مدير النظام) يُنشأ من صفحة الإعداد `/setup`.
    عند النشر على الإنترنت: نضبط متغيّرات البيئة أدناه حتى لا يستطيع أي زائر
    تولّي حساب المدير عبر رابط `/setup` العام.
    """
    with connect() as conn:  # اتصال
        conn.executescript(SCHEMA)  # إنشاء الجداول والفهارس
        _migrate(conn)  # ترقية قواعد البيانات القديمة
    ensure_admin_from_env()  # مدير من البيئة (للنشر)


def ensure_admin_from_env() -> None:
    """ينشئ حساب مدير النظام من متغيّرات البيئة إن لم يوجد أي مدير نشط.

    المتغيّرات:
      SEPSISGUARD_ADMIN_USER  اسم الدخول (مطلوب)
      SEPSISGUARD_ADMIN_PASS  كلمة المرور (مطلوب — 8 أحرف على الأقل)
      SEPSISGUARD_ADMIN_NAME  الاسم الكامل (اختياري)
    """
    username = os.environ.get("SEPSISGUARD_ADMIN_USER", "").strip()  # اسم الدخول
    password = os.environ.get("SEPSISGUARD_ADMIN_PASS", "")  # كلمة المرور
    if not username or len(password) < 8:  # لم تُضبط أو قصيرة
        return
    if count_active_admins() > 0:  # يوجد مدير بالفعل
        return
    if username_taken(username):  # الاسم محجوز
        return
    full_name = os.environ.get("SEPSISGUARD_ADMIN_NAME", "مدير النظام").strip() or "مدير النظام"
    uid = create_user(username, password, full_name, "admin")  # إنشاء الحساب
    log_audit(None, "admin_from_env", f"user:{uid}", "إنشاء المدير من متغيّرات البيئة")  # تدقيق


def _migrate(conn: sqlite3.Connection) -> None:
    """يضيف الأعمدة الجديدة لقواعد البيانات المُنشأة بنسخة أقدم (ترقية آمنة)."""
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(users)")}  # أعمدة جدول المستخدمين
    if "specialty" not in columns:  # عمود التخصص/القسم غير موجود
        conn.execute("ALTER TABLE users ADD COLUMN specialty TEXT")  # أضفه


def count_active_admins() -> int:
    """يعيد عدد حسابات مديري النظام النشطة (لتحديد إن كان النظام بحاجة لإعداد أولي)."""
    with connect() as conn:  # اتصال
        row = conn.execute(
            "SELECT COUNT(*) AS c FROM users WHERE role = 'admin' AND is_active = 1"
        ).fetchone()  # العدّ
    return int(row["c"])  # العدد


# -----------------------------------------------------------------------------
# 3) سجل التدقيق (Audit log)
# -----------------------------------------------------------------------------
def log_audit(user: dict | None, action: str, target: str = "", detail: str = "") -> None:
    """يسجّل عملية في سجل التدقيق (من فعل ماذا ومتى)."""
    with connect() as conn:  # اتصال
        conn.execute(
            "INSERT INTO audit_log (user_id, username, action, target, detail, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"] if user else None, user["username"] if user else "system",
             action, target, detail, now_str()),
        )


def list_audit(limit: int = 200) -> list[dict]:
    """يعيد آخر عمليات سجل التدقيق."""
    with connect() as conn:  # اتصال
        rows = conn.execute(
            "SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()  # القراءة
    return [dict(r) for r in rows]  # قواميس


def count_audit() -> int:
    """يعيد العدد الكلي لعمليات سجل التدقيق."""
    with connect() as conn:  # اتصال
        return int(conn.execute("SELECT COUNT(*) AS c FROM audit_log").fetchone()["c"])


def delete_audit_many(ids: list[int]) -> int:
    """يحذف عمليات محددة من سجل التدقيق ويعيد عدد ما حُذف فعلاً."""
    if not ids:  # لا معرّفات
        return 0
    marks = ",".join("?" * len(ids))  # علامات الاستفهام بعدد المعرّفات
    with connect() as conn:  # اتصال
        cur = conn.execute(f"DELETE FROM audit_log WHERE id IN ({marks})", list(ids))  # الحذف
        return int(cur.rowcount)  # العدد المحذوف


def clear_audit() -> int:
    """يحذف كل سجل التدقيق ويعيد عدد العمليات المحذوفة."""
    with connect() as conn:  # اتصال
        cur = conn.execute("DELETE FROM audit_log")  # الحذف الكامل
        return int(cur.rowcount)  # العدد المحذوف


# -----------------------------------------------------------------------------
# 4) المستخدمون
# -----------------------------------------------------------------------------
def get_user_by_username(username: str) -> dict | None:
    """يعيد مستخدماً باسم الدخول (مع بصمة كلمة المرور للتحقق)."""
    with connect() as conn:  # اتصال
        row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()  # البحث
    return dict(row) if row else None  # النتيجة


def get_user(user_id: int) -> dict | None:
    """يعيد مستخدماً بمعرّفه."""
    with connect() as conn:  # اتصال
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()  # البحث
    return dict(row) if row else None  # النتيجة


def list_users() -> list[dict]:
    """يعيد كل المستخدمين مرتبين بالدور ثم الاسم."""
    with connect() as conn:  # اتصال
        rows = conn.execute(
            "SELECT * FROM users ORDER BY role, full_name"
        ).fetchall()  # القراءة
    return [dict(r) for r in rows]  # قواميس


def create_user(username: str, password: str, full_name: str, role: str,
                phone: str = "", specialty: str = "") -> int:
    """ينشئ مستخدماً جديداً ويعيد معرّفه."""
    with connect() as conn:  # اتصال
        cur = conn.execute(
            "INSERT INTO users (username, password_hash, full_name, role, phone, specialty, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (username.strip(), hash_password(password), full_name.strip(), role,
             phone.strip(), specialty.strip(), now_str()),
        )  # الإدراج
        return int(cur.lastrowid)  # المعرّف


def set_password(user_id: int, password: str) -> None:
    """يغيّر كلمة مرور مستخدم."""
    with connect() as conn:  # اتصال
        conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(password), user_id))


def set_user_active(user_id: int, active: bool) -> None:
    """يوقف أو يفعّل حساب مستخدم."""
    with connect() as conn:  # اتصال
        conn.execute("UPDATE users SET is_active = ? WHERE id = ?", (1 if active else 0, user_id))


def set_user_role(user_id: int, role: str) -> None:
    """يغيّر دور مستخدم."""
    with connect() as conn:  # اتصال
        conn.execute("UPDATE users SET role = ? WHERE id = ?", (role, user_id))


def update_user(user_id: int, full_name: str, username: str, phone: str,
                role: str, is_active: bool, specialty: str = "") -> None:
    """يحدّث بيانات مستخدم كاملة (الاسم، اسم الدخول، الجوال، التخصص، الدور، الحالة)."""
    with connect() as conn:  # اتصال
        conn.execute(
            "UPDATE users SET full_name = ?, username = ?, phone = ?, specialty = ?,"
            " role = ?, is_active = ? WHERE id = ?",
            (full_name.strip(), username.strip(), phone.strip(), specialty.strip(),
             role, 1 if is_active else 0, user_id),
        )


def username_taken(username: str, exclude_id: int | None = None) -> bool:
    """يتحقق إن كان اسم الدخول مستخدماً من حساب آخر."""
    with connect() as conn:  # اتصال
        row = conn.execute(
            "SELECT id FROM users WHERE username = ? AND id <> ?",
            (username.strip(), exclude_id or 0),
        ).fetchone()  # البحث
    return row is not None  # مستخدم


def delete_user(user_id: int) -> None:
    """يحذف مستخدماً."""
    with connect() as conn:  # اتصال
        conn.execute("DELETE FROM users WHERE id = ?", (user_id,))


# -----------------------------------------------------------------------------
# 5) المرضى
# -----------------------------------------------------------------------------
def next_patient_code() -> str:
    """يولّد رمز ملف مريض جديد بالصيغة PT-0001."""
    with connect() as conn:  # اتصال
        row = conn.execute("SELECT MAX(id) AS m FROM patients").fetchone()  # أكبر معرّف
    return "PT-%04d" % ((row["m"] or 0) + 1)  # الرمز التالي


def create_patient(full_name: str, national_id: str = "", age: float | None = None,
                   sex: int | None = None, phone: str = "", notes: str = "",
                   user_id: int | None = None, created_by: int | None = None) -> int:
    """ينشئ ملف مريض جديد ويعيد معرّفه."""
    with connect() as conn:  # اتصال
        cur = conn.execute(
            "INSERT INTO patients (code, full_name, national_id, age, sex, phone, notes,"
            " user_id, created_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (next_patient_code(), full_name.strip(), national_id.strip(), age, sex,
             phone.strip(), notes.strip(), user_id, created_by, now_str()),
        )  # الإدراج
        return int(cur.lastrowid)  # المعرّف


def get_patient(patient_id: int) -> dict | None:
    """يعيد ملف مريض بمعرّفه."""
    with connect() as conn:  # اتصال
        row = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()  # البحث
    return dict(row) if row else None  # النتيجة


def get_patient_by_user(user_id: int) -> dict | None:
    """يعيد ملف المريض المرتبط بحساب مستخدم (لدور المريض)."""
    with connect() as conn:  # اتصال
        row = conn.execute("SELECT * FROM patients WHERE user_id = ?", (user_id,)).fetchone()  # البحث
    return dict(row) if row else None  # النتيجة


def list_patients(search: str = "") -> list[dict]:
    """يعيد المرضى مع عدد الحالات وأحدث خطر لكل مريض (للقائمة والفرز)."""
    sql = """
    SELECT p.*,
           (SELECT COUNT(*) FROM cases c WHERE c.patient_id = p.id) AS case_count,
           (SELECT c.probability FROM cases c WHERE c.patient_id = p.id
             ORDER BY c.created_at DESC, c.id DESC LIMIT 1) AS last_probability,
           (SELECT c.risk_level FROM cases c WHERE c.patient_id = p.id
             ORDER BY c.created_at DESC, c.id DESC LIMIT 1) AS last_risk,
           (SELECT c.created_at FROM cases c WHERE c.patient_id = p.id
             ORDER BY c.created_at DESC, c.id DESC LIMIT 1) AS last_at
      FROM patients p
    """
    params: list[Any] = []  # معاملات الاستعلام
    if search.strip():  # بحث
        sql += " WHERE p.full_name LIKE ? OR p.code LIKE ? OR p.national_id LIKE ?"
        like = "%" + search.strip() + "%"  # نمط البحث
        params = [like, like, like]
    sql += " ORDER BY p.id DESC"  # الأحدث أولاً
    with connect() as conn:  # اتصال
        rows = conn.execute(sql, params).fetchall()  # القراءة
    return [dict(r) for r in rows]  # قواميس


def delete_patient(patient_id: int) -> None:
    """يحذف ملف مريض وكل حالاته."""
    with connect() as conn:  # اتصال
        conn.execute("DELETE FROM patients WHERE id = ?", (patient_id,))


def link_patient_user(patient_id: int, user_id: int) -> None:
    """يربط ملف مريض بحساب مستخدم."""
    with connect() as conn:  # اتصال
        conn.execute("UPDATE patients SET user_id = ? WHERE id = ?", (user_id, patient_id))


# -----------------------------------------------------------------------------
# 6) الحالات (نتائج التحليل المحفوظة)
# -----------------------------------------------------------------------------
def add_case(patient_id: int, payload: dict, result: dict, created_by: int | None) -> int:
    """يحفظ حالة تحليل كاملة (المدخلات + نتيجة الوكيل) ويعيد معرّفها."""
    with connect() as conn:  # اتصال
        cur = conn.execute(
            "INSERT INTO cases (patient_id, created_by, created_at, payload, result,"
            " probability, prediction, risk_level) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (patient_id, created_by, now_str(),
             json.dumps(payload, ensure_ascii=False),  # المدخلات
             json.dumps(result, ensure_ascii=False),  # النتيجة الكاملة
             float(result["probability"]), int(result["prediction"]), result["risk_level"]),
        )  # الإدراج
        return int(cur.lastrowid)  # المعرّف


def _case_row(row: sqlite3.Row) -> dict:
    """يحوّل صف حالة إلى قاموس مع فك حقول JSON."""
    item = dict(row)  # الأساس
    try:  # فك النتائج
        item["result"] = json.loads(item["result"])  # النتيجة
    except Exception:  # تالفة
        item["result"] = {}
    try:  # فك المدخلات
        item["payload"] = json.loads(item["payload"])  # المدخلات
    except Exception:  # تالفة
        item["payload"] = {}
    return item  # القاموس


def list_cases(patient_id: int) -> list[dict]:
    """يعيد كل حالات مريض من الأحدث للأقدم."""
    with connect() as conn:  # اتصال
        rows = conn.execute(
            "SELECT * FROM cases WHERE patient_id = ? ORDER BY created_at DESC, id DESC",
            (patient_id,),
        ).fetchall()  # القراءة
    return [_case_row(r) for r in rows]  # النتائج


def get_case(case_id: int) -> dict | None:
    """يعيد حالة واحدة بمعرّفها."""
    with connect() as conn:  # اتصال
        row = conn.execute("SELECT * FROM cases WHERE id = ?", (case_id,)).fetchone()  # البحث
    return _case_row(row) if row else None  # النتيجة


def triage_queue(limit: int = 50) -> list[dict]:
    """طابور الفرز: أحدث حالة لكل مريض مرتّبة من الأخطر إلى الأقل."""
    sql = """
    SELECT c.*, p.full_name, p.code AS patient_code, p.id AS pid
      FROM cases c
      JOIN patients p ON p.id = c.patient_id
     WHERE c.id IN (SELECT MAX(id) FROM cases GROUP BY patient_id)
     ORDER BY c.probability DESC, c.created_at DESC
     LIMIT ?
    """
    with connect() as conn:  # اتصال
        rows = conn.execute(sql, (limit,)).fetchall()  # القراءة
    return [_case_row(r) for r in rows]  # النتائج


def recent_cases(limit: int = 10) -> list[dict]:
    """أحدث الحالات المحفوظة (للوحة الإحصاءات)."""
    sql = """
    SELECT c.*, p.full_name, p.code AS patient_code
      FROM cases c JOIN patients p ON p.id = c.patient_id
     ORDER BY c.created_at DESC, c.id DESC LIMIT ?
    """
    with connect() as conn:  # اتصال
        rows = conn.execute(sql, (limit,)).fetchall()  # القراءة
    return [_case_row(r) for r in rows]  # النتائج


def dashboard_stats() -> dict:
    """إحصاءات اللوحة: عدد المرضى والحالات وتوزيع الخطورة وحالات اليوم."""
    today = datetime.now().strftime("%Y-%m-%d")  # تاريخ اليوم
    with connect() as conn:  # اتصال
        patients = conn.execute("SELECT COUNT(*) AS c FROM patients").fetchone()["c"]  # المرضى
        cases = conn.execute("SELECT COUNT(*) AS c FROM cases").fetchone()["c"]  # الحالات
        today_cases = conn.execute(
            "SELECT COUNT(*) AS c FROM cases WHERE created_at LIKE ?", (today + "%",)
        ).fetchone()["c"]  # حالات اليوم
        critical = conn.execute(
            "SELECT COUNT(*) AS c FROM cases WHERE probability >= 0.8 AND created_at LIKE ?",
            (today + "%",),
        ).fetchone()["c"]  # الحالات الحرجة اليوم
        avg_row = conn.execute("SELECT AVG(probability) AS a FROM cases").fetchone()  # المتوسط
        dist_rows = conn.execute(
            "SELECT risk_level, COUNT(*) AS c FROM cases GROUP BY risk_level"
        ).fetchall()  # التوزيع
    return {
        "patients": patients,
        "cases": cases,
        "today_cases": today_cases,
        "critical_today": critical,
        "avg_probability": float(avg_row["a"] or 0.0),
        "distribution": {r["risk_level"]: r["c"] for r in dist_rows},
    }


def risk_series(patient_id: int) -> list[dict]:
    """سلسلة زمنية لتطوّر خطر مريض (للرسم البياني)."""
    with connect() as conn:  # اتصال
        rows = conn.execute(
            "SELECT created_at, probability, risk_level FROM cases"
            " WHERE patient_id = ? ORDER BY created_at ASC, id ASC",
            (patient_id,),
        ).fetchall()  # القراءة
    return [dict(r) for r in rows]  # النتائج


init_db()  # تهيئة القاعدة عند الاستيراد
