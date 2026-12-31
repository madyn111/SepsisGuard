# =============================================================================
#  مشروع SepsisGuard — نظام الإنذار المبكر لإنتان الدم
#  الملف: web/security.py
#  الوظيفة: أمان الحسابات — تشفير كلمات المرور (PBKDF2) وتوقيع جلسة المستخدم.
#           لا يحتاج أي مكتبة خارجية: نستخدم hashlib/hmac من المكتبة القياسية.
# =============================================================================

from __future__ import annotations  # توقيعات أنواع حديثة

import base64  # لترميز الجلسة
import hashlib  # دوال التجزئة
import hmac  # التوقيع المتماثل (HMAC)
import json  # لقراءة/كتابة حمولة الجلسة
import os  # لقراءة المفتاح السري من البيئة
import secrets  # توليد قيم عشوائية آمنة
import time  # وقت إصدار الجلسة
from pathlib import Path  # للمسارات

# -----------------------------------------------------------------------------
# 1) المفتاح السري لتوقيع الجلسات
# -----------------------------------------------------------------------------
# نقرأه من متغير البيئة SEPSISGUARD_SECRET، وإن لم يوجد نولّده ونحفظه في
# data/.secret حتى تبقى الجلسات صالحة بعد إعادة تشغيل الخادم.
_ROOT = Path(__file__).resolve().parent.parent  # مجلد المشروع
_SECRET_FILE = _ROOT / "data" / ".secret"  # ملف المفتاح المحلي


def _load_secret() -> bytes:
    """يعيد المفتاح السري: من البيئة أولاً، ثم من الملف، ثم يولّده ويحفظه."""
    env = os.environ.get("SEPSISGUARD_SECRET")  # من البيئة
    if env:  # إن وُجد
        return env.encode("utf-8")  # استخدمه
    if _SECRET_FILE.exists():  # ملف محفوظ مسبقاً
        return _SECRET_FILE.read_bytes()  # اقرأه
    _SECRET_FILE.parent.mkdir(parents=True, exist_ok=True)  # تأكد من المجلد
    secret = secrets.token_bytes(48)  # ولّد مفتاحاً قوياً
    _SECRET_FILE.write_bytes(secret)  # احفظه
    return secret  # أرجعه


SECRET: bytes = _load_secret()  # المفتاح المستخدم في التوقيع
SESSION_COOKIE = "sg_session"  # اسم كوكي الجلسة
SESSION_MAX_AGE = 60 * 60 * 12  # صلاحية الجلسة: 12 ساعة

# عند النشر على الإنترنت (HTTPS) نضع علامة Secure على الكوكي عبر SEPSISGUARD_HTTPS=1
COOKIE_SECURE = os.environ.get("SEPSISGUARD_HTTPS", "").strip().lower() in ("1", "true", "yes")

# -----------------------------------------------------------------------------
# 2) تشفير كلمات المرور (PBKDF2-HMAC-SHA256)
# -----------------------------------------------------------------------------
_PBKDF2_ITERATIONS = 200_000  # عدد التكرارات (يزيد صعوبة التخمين)


def hash_password(password: str) -> str:
    """يحوّل كلمة المرور إلى بصمة آمنة بالصيغة: pbkdf2_sha256$iters$salt$hash."""
    salt = secrets.token_bytes(16)  # ملح عشوائي لكل مستخدم
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _PBKDF2_ITERATIONS)  # البصمة
    return "pbkdf2_sha256$%d$%s$%s" % (  # تجميع الحقول
        _PBKDF2_ITERATIONS,
        base64.b16encode(salt).decode("ascii"),
        base64.b16encode(digest).decode("ascii"),
    )


def verify_password(password: str, stored: str) -> bool:
    """يتحقق من مطابقة كلمة المرور للبصمة المخزّنة (مقارنة زمنية ثابتة)."""
    try:  # تفكيك البصمة
        algo, iters, salt_hex, hash_hex = stored.split("$")  # الحقول
        if algo != "pbkdf2_sha256":  # خوارزمية غير معروفة
            return False
        salt = base64.b16decode(salt_hex)  # الملح
        expected = base64.b16decode(hash_hex)  # البصمة الأصلية
    except Exception:  # بصمة تالفة
        return False
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, int(iters))  # احسب
    return hmac.compare_digest(digest, expected)  # مقارنة آمنة


# -----------------------------------------------------------------------------
# 3) توقيع جلسة المستخدم (كوكي موقّع ذاتياً — بلا مكتبات خارجية)
# -----------------------------------------------------------------------------
def _b64e(raw: bytes) -> str:
    """ترميز Base64 آمن للاستخدام في الكوكيز (بلا + أو /)."""
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _b64d(text: str) -> bytes:
    """فك ترميز Base64 مع إعادة الحشو المحذوف."""
    pad = "=" * (-len(text) % 4)  # حشو ناقص
    return base64.urlsafe_b64decode(text + pad)


def make_session(user_id: int, role: str) -> str:
    """ينشئ كوكي جلسة موقّعاً يحوي معرّف المستخدم ودوره ووقت الإصدار."""
    payload = {"uid": user_id, "role": role, "iat": int(time.time())}  # الحمولة
    body = _b64e(json.dumps(payload, separators=(",", ":")).encode("utf-8"))  # ترميز
    sig = _b64e(hmac.new(SECRET, body.encode("ascii"), hashlib.sha256).digest())  # التوقيع
    return body + "." + sig  # القيمة النهائية


def read_session(token: str | None) -> dict | None:
    """يفكّ الجلسة ويتحقق من توقيعها وصلاحيتها، ويعيد الحمولة أو None."""
    if not token or "." not in token:  # قيمة غائبة أو مشوّهة
        return None
    body, sig = token.rsplit(".", 1)  # الفصل
    expected = _b64e(hmac.new(SECRET, body.encode("ascii"), hashlib.sha256).digest())  # التوقيع المتوقع
    if not hmac.compare_digest(sig, expected):  # توقيع غير صالح
        return None
    try:  # فك الحمولة
        payload = json.loads(_b64d(body).decode("utf-8"))  # JSON
    except Exception:  # تالف
        return None
    if int(time.time()) - int(payload.get("iat", 0)) > SESSION_MAX_AGE:  # منتهية
        return None
    return payload  # صالحة


# -----------------------------------------------------------------------------
# 4) توليد رموز ومراجع مساعدة
# -----------------------------------------------------------------------------
def new_token(n: int = 16) -> str:
    """رمز عشوائي آمن (يُستخدم لرموز التحقق أو إعادة التعيين)."""
    return secrets.token_urlsafe(n)
