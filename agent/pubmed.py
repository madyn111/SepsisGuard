# =============================================================================
#  مشروع SepsisGuard — نظام الإنذار المبكر لإنتان الدم
#  الملف: agent/pubmed.py
#  الوظيفة: أداة الوكيل الثانية — البحث في قاعدة PubMed عبر واجهة E-utilities
#           المجانية (التابعة للمكتبة الوطنية الأمريكية للطب NLM).
#           تجلب أحدث الأوراق البحثية المحكّمة لربط حالة المريض بالأدلة العلمية.
# =============================================================================

from __future__ import annotations  # لتوقيعات أنواع حديثة

import concurrent.futures as futures  # لجلب ملخصات عدة أوراق بالتوازي (تسريع)
import xml.etree.ElementTree as ET  # لتحليل رد PubMed بصيغة XML

import requests  # لإرسال طلبات HTTP للواجهة

ESEARCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"  # نقطة البحث
EFETCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"  # نقطة جلب التفاصيل

# ربط المؤشرات الطبية بأسماء البحث الإنجليزية الدقيقة (MeSH / مصطلحات سريرية)
CLINICAL_TERMS = {
    "HR": "tachycardia",              # تسرّع القلب
    "SBP": "hypotension",             # انخفاض ضغط الدم
    "MAP": "hypotension",             # متوسط الضغط المنخفض
    "Resp": "tachypnea",              # تسرّع التنفس
    "Temp": "fever",                  # الحرارة
    "O2Sat": "hypoxemia",             # نقص الأكسجين
    "WBC": "leukocytosis",            # ارتفاع الكريات
    "Lactate": "hyperlactatemia",     # ارتفاع اللاكتات
    "Platelets": "thrombocytopenia",  # نقص الصفائح
    "Creatinine": "acute kidney injury",  # إصابة الكلى الحادة
    "GCS": "altered mental status",   # تغيّر الوعي
    "qSOFA": "qSOFA",                 # مقياس qSOFA
}


def build_query(abnormal_features: list[str], extra: str = "") -> str:
    """يبني استعلام PubMed من المؤشرات غير الطبيعية لمريض معيّن."""
    terms = []  # المصطلحات
    for feature in abnormal_features:  # المرور على المؤشرات
        term = CLINICAL_TERMS.get(feature)  # تحويلها إلى مصطلح إنجليزي
        if term and term not in terms:  # إضافة دون تكرار
            terms.append(term)  # أضف
    core = " OR ".join(f'"{t}"' for t in terms) if terms else '"sepsis"'  # جزء المؤشرات
    query = f'sepsis AND ({core})'  # الاستعلام الأساسي: إنتان + المؤشرات
    if extra:  # إن أراد المستخدم إضافة موضوع (مثل treatment)
        query += f" AND ({extra})"  # أضف الموضوع
    return query  # إرجاع الاستعلام


def search_pubmed(query: str, retmax: int = 5, timeout: int = 25) -> list[dict]:
    """يبحث في PubMed ويعيد قائمة أوراق (العنوان، المجلة، السنة، المؤلفون، الرابط)."""
    try:  # نغلّف كل شيء ليكون الوكيل صامداً عند انقطاع الإنترنت
        params = {  # معاملات البحث
            "db": "pubmed",  # قاعدة PubMed
            "term": query,  # الاستعلام
            "retmode": "json",  # صيغة الاستجابة JSON
            "retmax": retmax,  # عدد النتائج
            "sort": "relevance",  # الترتيب حسب الملاءمة
            "tool": "SepsisGuard",  # اسم التطبيق (أخلاقيات استخدام الواجهة)
        }
        resp = requests.get(ESEARCH_URL, params=params, timeout=timeout)  # طلب البحث
        resp.raise_for_status()  # رفع خطأ عند فشل الطلب
        idlist = resp.json().get("esearchresult", {}).get("idlist", [])  # قائمة المعرّفات PMID
        if not idlist:  # لا نتائج
            return []  # أعد قائمة فارغة

        # جلب ملخصات كل الأوراق في طلب واحد عبر efetch (XML)
        fetch_params = {"db": "pubmed", "id": ",".join(idlist), "retmode": "xml", "tool": "SepsisGuard"}  # معاملات الجلب
        fresp = requests.get(EFETCH_URL, params=fetch_params, timeout=timeout)  # طلب الجلب
        fresp.raise_for_status()  # التحقق
        return _parse_pubmed_xml(fresp.text)  # تحليل XML وإرجاع القائمة
    except Exception as exc:  # في حال أي خطأ (شبكة/تحليل)
        return [{"error": f"تعذّر الوصول إلى PubMed: {exc}"}]  # أعد رسالة الخطأ للعرض


def _parse_pubmed_xml(xml_text: str) -> list[dict]:
    """يحلّل رد PubMed بصيغة XML ويستخرج أهم حقول كل ورقة."""
    root = ET.fromstring(xml_text)  # جذر الشجرة
    articles = []  # النتائج
    for art in root.findall(".//PubmedArticle"):  # المرور على كل مقال
        pmid = art.findtext(".//PMID", default="")  # معرّف PubMed
        title = art.findtext(".//ArticleTitle", default="بدون عنوان")  # العنوان
        journal = art.findtext(".//Journal/Title", default="")  # اسم المجلة
        year = art.findtext(".//JournalIssue/PubDate/Year", default="")  # السنة
        if not year:  # أحياناً تُكتب السنة بصيغة MedlineDate
            year = (art.findtext(".//JournalIssue/PubDate/MedlineDate", default="") or "")[:4]  # خذ أول 4 أرقام

        authors = []  # المؤلفون
        for author in art.findall(".//AuthorList/Author")[:3]:  # أول ثلاثة مؤلفين
            last = author.findtext("LastName", default="")  # اسم العائلة
            initials = author.findtext("Initials", default="")  # الأحرف الأولى
            if last:  # إن وُجد اسم
                authors.append(f"{last} {initials}".strip())  # أضفه

        articles.append({  # تجميع بيانات الورقة
            "pmid": pmid,  # المعرّف
            "title": (title or "").strip(),  # العنوان
            "journal": journal,  # المجلة
            "year": year,  # السنة
            "authors": authors,  # المؤلفون
            "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/" if pmid else "",  # الرابط الرسمي
        })
    return articles  # إرجاع القائمة


def parallel_searches(queries: list[str], retmax: int = 4) -> dict:
    """يشغّل عدة استعلامات PubMed بالتوازي ويعيد نتائجها مرتبطة بكل استعلام."""
    results = {}  # قاموس النتائج
    with futures.ThreadPoolExecutor(max_workers=min(3, max(1, len(queries)))) as pool:  # مجموعة خيوط
        mapping = {pool.submit(search_pubmed, q, retmax): q for q in queries}  # إرسال المهام
        for fut in futures.as_completed(mapping):  # مع اكتمال كل مهمة
            q = mapping[fut]  # الاستعلام المقابل
            results[q] = fut.result()  # خزّن نتيجته
    return results  # إرجاع النتائج
