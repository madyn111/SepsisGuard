/* =============================================================================
   SepsisGuard — سكربت الواجهة العام
   يوفّر: تبديل السمة، إشعارات Toast، والتفاعلات الدقيقة (Micro-interactions):
     • موجة ضوئية (Ripple) من نقطة الضغط على كل زر.
     • إضاءة خافتة تتبع المؤشر على البطاقات (Spotlight).
     • عدّاد أرقام متحرك للنتائج (Animated Counter).
     • مؤشر تحميل أنيق مع نبض قلب مصغّر لزر التحليل.
     • انتقال انزلاقي ناعم عند تبديل التبويبات.
   الأداء: نستخدم transform/opacity فقط، وrequestAnimationFrame لتجميع القراءات.
   ============================================================================= */

/* ===== تبديل السمة (فاتح / داكن) ===== */
(function () {
  var btn = document.getElementById("themeBtn");
  if (!btn) return;
  btn.addEventListener("click", function () {
    var html = document.documentElement;
    var next = html.getAttribute("data-theme") === "light" ? "dark" : "light";
    html.setAttribute("data-theme", next);
    localStorage.setItem("sg-theme", next);
    toast(next === "light" ? "السمة الفاتحة ☀️" : "السمة الداكنة 🌙");
  });
})();

/* ===== إشعار Toast ===== */
function toast(message, kind) {
  var box = document.getElementById("toasts");
  if (!box) return;
  var el = document.createElement("div");
  el.className = "toast" + (kind ? " " + kind : "");
  el.textContent = message;
  box.appendChild(el);
  setTimeout(function () { el.remove(); }, 4000);
}

/* ===== هل المستخدم يفضّل تقليل الحركة؟ ===== */
var REDUCED = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/* ===== 1) موجة ضوئية (Ripple) من نقطة الضغط ===== */
document.addEventListener("pointerdown", function (e) {
  if (REDUCED) return;                                   // احترام تفضيل تقليل الحركة
  var el = e.target.closest(".btn, .tab, .icon-btn, .role-card");
  if (!el) return;
  var rect = el.getBoundingClientRect();
  var size = Math.max(rect.width, rect.height) * 2;      // قطر الموجة يغطّي العنصر
  var span = document.createElement("span");
  span.className = "ripple";
  span.style.width = span.style.height = size + "px";
  span.style.left = (e.clientX - rect.left - size / 2) + "px";
  span.style.top = (e.clientY - rect.top - size / 2) + "px";
  el.appendChild(span);
  span.addEventListener("animationend", function () { span.remove(); }, { once: true });
}, { passive: true });

/* ===== 2) إضاءة خافتة تتبع المؤشر (Spotlight) ===== */
(function () {
  if (REDUCED) return;
  var SELECTOR = ".panel, .stat, .auth-card, .role-card";
  var current = null, frame = 0, lastX = 0, lastY = 0;

  function clear(el) {                                   // إزالة الإضاءة عند الخروج
    if (!el) return;
    el.style.removeProperty("--mx");
    el.style.removeProperty("--my");
  }

  document.addEventListener("pointermove", function (e) {
    var el = e.target.closest(SELECTOR);
    if (el !== current) { clear(current); current = el; } // تبديل العنصر المُضاء
    if (!el) return;
    lastX = e.clientX; lastY = e.clientY;
    if (frame) return;                                    // تجميع التحديثات في إطار واحد
    frame = requestAnimationFrame(function () {
      frame = 0;
      if (!current) return;
      var r = current.getBoundingClientRect();
      current.style.setProperty("--mx", (lastX - r.left) + "px");
      current.style.setProperty("--my", (lastY - r.top) + "px");
    });
  }, { passive: true });

  document.addEventListener("pointerleave", function () { clear(current); current = null; }, true);
})();

/* ===== 3) عدّاد أرقام متحرك (Animated Counter) ===== */
function animateCount(el, target, opts) {
  opts = opts || {};
  var decimals = opts.decimals !== undefined ? opts.decimals
    : (el.dataset.decimals !== undefined ? parseInt(el.dataset.decimals, 10) : 1);
  var suffix = opts.suffix !== undefined ? opts.suffix : (el.dataset.suffix || "");
  var duration = opts.duration || 900;
  if (!isFinite(target)) { el.textContent = "—"; return; }
  if (REDUCED) { el.textContent = target.toFixed(decimals) + suffix; return; }
  var start = performance.now();
  function ease(t) { return 1 - Math.pow(1 - t, 3); }     // تسارع ناعم ثم استقرار
  function step(now) {
    var t = Math.min(1, (now - start) / duration);
    el.textContent = (target * ease(t)).toFixed(decimals) + suffix;
    if (t < 1) requestAnimationFrame(step);
    else el.textContent = target.toFixed(decimals) + suffix;
  }
  el.textContent = (0).toFixed(decimals) + suffix;        // البداية من صفر
  requestAnimationFrame(step);
}

function initCounters(root) {
  (root || document).querySelectorAll("[data-count]").forEach(function (el) {
    if (el.dataset.counted === "1") return;
    el.dataset.counted = "1";
    animateCount(el, parseFloat(el.dataset.count));
  });
}

/* ===== 4) مؤشر تحميل أنيق مع نبض قلب مصغّر ===== */
var HEART_SVG =
  '<svg class="beat" viewBox="0 0 24 24" aria-hidden="true">' +
  '<path fill="currentColor" d="M12 21s-7.5-4.7-9.4-9A5.4 5.4 0 0 1 12 6.2 5.4 5.4 0 0 1 21.4 12C19.5 16.3 12 21 12 21z"/></svg>';

function startLoading(btn, text) {
  if (!btn || btn.dataset.loading === "1") return;
  btn.dataset.loading = "1";
  btn.dataset.label = btn.innerHTML;                      // نحفظ النص الأصلي
  btn.classList.add("loading");
  btn.disabled = true;
  btn.innerHTML = HEART_SVG + (text || "جارٍ التحليل") +
    '<span class="dots"><i></i><i></i><i></i></span>';
}

function stopLoading(btn) {
  if (!btn) return;
  btn.dataset.loading = "";
  btn.classList.remove("loading");
  btn.disabled = false;
  if (btn.dataset.label) btn.innerHTML = btn.dataset.label;
}

/* ===== 5) انتقال انزلاقي ناعم بين التبويبات ===== */
function showPanel(id) {
  var el = document.getElementById(id);
  if (!el) return;
  el.hidden = false;
  el.classList.remove("enter");
  void el.offsetWidth;                                    // إعادة تشغيل الأنيميشن
  if (!REDUCED) el.classList.add("enter");
}

/* ===== تهيئة عامة ===== */
document.addEventListener("DOMContentLoaded", function () {
  document.querySelectorAll("[data-toast]").forEach(function (el) {
    toast(el.textContent.trim(), el.dataset.toast === "ok" ? "ok" : "bad");
  });
  initCounters(document);                                 // تشغيل كل العدّادات في الصفحة
});

/* واجهة صغيرة متاحة للقوالب المضمّنة */
window.sg = {
  toast: toast,
  count: animateCount,
  startLoading: startLoading,
  stopLoading: stopLoading,
  showPanel: showPanel,
  reduced: REDUCED,
};
