/* =====================================================================
   RepairHub flow.js
   Everything that makes the UI react to the system flow and to the user.
   No dependencies. Safe to include on every page (including the admin page).

   1. stage sync     aura palette cross-fades from the previous page's palette
   2. flow rail      Register -> Verify -> Done, Sign in -> Code -> Dashboard,
                     Recovery (4 steps). Progress animates from the last step.
   3. buttons        ripple, loading state on submit, magnetic hero buttons
   4. surfaces       cursor-lit panel rims, aura parallax, sticky header state
   5. details        active nav link, captcha refresh, OTP-complete, idle ring
   ===================================================================== */
(function () {
    "use strict";

    var d = document;
    var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    var finePointer = window.matchMedia && window.matchMedia("(pointer: fine)").matches;

    function store(key, value) {
        try {
            if (value === undefined) { return sessionStorage.getItem(key); }
            sessionStorage.setItem(key, value);
        } catch (e) { /* storage blocked: the UI simply skips the transition memory */ }
        return null;
    }

    function ready(fn) {
        if (d.readyState === "loading") { d.addEventListener("DOMContentLoaded", fn); } else { fn(); }
    }

    /* ---------- 1. Stage sync ---------- */
    function syncStage() {
        var body = d.body;
        var target = body.getAttribute("data-target");
        var current = target || body.getAttribute("data-stage");

        if (target) {
            if (reduceMotion) {
                body.setAttribute("data-stage", target);
                body.removeAttribute("data-target");
            } else {
                // two frames, so the browser paints the previous palette first
                requestAnimationFrame(function () {
                    requestAnimationFrame(function () {
                        body.setAttribute("data-stage", target);
                        body.removeAttribute("data-target");
                    });
                });
            }
        }
        store("rh.stage", current);
    }

    /* ---------- 2. Flow rail ---------- */
    var FLOWS = {
        signup:  ["Your details", "Verify email", "Account ready"],
        signin:  ["Credentials", "Email code", "Dashboard"],
        recover: ["Identify", "Security question", "Email code", "New password"]
    };

    var CHECK = '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4.5 10.5l3.6 3.6L15.5 6.5"/></svg>';

    function buildRail() {
        var body = d.body;
        var name = body.getAttribute("data-flow");
        var step = parseInt(body.getAttribute("data-step"), 10);
        var labels = FLOWS[name];
        var host = d.getElementById("flowRail");
        if (!labels || !host || !step) { return; }

        var n = labels.length;
        var saved = (store("rh.flow") || "").split(":");
        var before = saved[0] === name ? (parseInt(saved[1], 10) || 0) : 0;
        var from = (before > 0 && before < step) ? before : step;   // animate forward only

        var items = labels.map(function (label, i) {
            return '<li class="flow-step"><span class="flow-dot">' + CHECK + "<b>" + (i + 1) + '</b></span><span class="flow-label">' + label + "</span></li>";
        }).join("");

        host.innerHTML =
            '<nav class="flow-card" aria-label="Progress">' +
            '<ol class="flow-steps" style="--n:' + n + '">' + items +
            '<div class="flow-line" aria-hidden="true"><i class="flow-fill"></i><i class="flow-head"></i></div>' +
            "</ol></nav>";
        host.hidden = false;

        var list = host.querySelector(".flow-steps");
        var nodes = Array.prototype.slice.call(host.querySelectorAll(".flow-step"));

        function paint(s) {
            nodes.forEach(function (li, i) {
                var pos = i + 1;
                li.classList.toggle("is-done", pos < s);
                li.classList.toggle("is-current", pos === s);
                if (pos === s) { li.setAttribute("aria-current", "step"); } else { li.removeAttribute("aria-current"); }
            });
            list.style.setProperty("--progress", String(Math.min(s - 1, n - 1) / (n - 1)));
            list.classList.toggle("is-complete", s > n);
        }

        paint(from);
        if (from !== step) {
            var span = step - from;
            nodes.forEach(function (li, i) {
                var pos = i + 1;
                var delay = pos > from ? ((pos - from) / span) * 0.9 : 0;
                li.style.setProperty("--d", delay.toFixed(2) + "s");
            });
            requestAnimationFrame(function () {
                requestAnimationFrame(function () { paint(step); });
            });
        }
        store("rh.flow", name + ":" + step);
    }

    /* A page outside any flow forgets the rail position. */
    function forgetFlowIfLeft() {
        if (!d.body.getAttribute("data-flow")) { store("rh.flow", ""); }
    }

    /* ---------- 3. Buttons ---------- */
    function rippleOnPress() {
        if (reduceMotion) { return; }
        d.addEventListener("pointerdown", function (e) {
            var btn = e.target.closest && e.target.closest(".btn, .button");
            if (!btn || btn.disabled || btn.classList.contains("disabled")) { return; }
            var r = btn.getBoundingClientRect();
            var size = Math.max(r.width, r.height) * 2;
            var dot = d.createElement("span");
            dot.className = "rh-ripple";
            dot.style.width = dot.style.height = size + "px";
            dot.style.left = (e.clientX - r.left - size / 2) + "px";
            dot.style.top = (e.clientY - r.top - size / 2) + "px";
            btn.appendChild(dot);
            setTimeout(function () { if (dot.parentNode) { dot.parentNode.removeChild(dot); } }, 700);
        }, { passive: true });
    }

    function loadingOnSubmit() {
        d.addEventListener("submit", function (e) {
            var form = e.target;
            var btn = e.submitter || (form.querySelector && form.querySelector('button[type="submit"], button:not([type])'));
            if (!btn || !btn.classList || !(btn.classList.contains("btn") || btn.classList.contains("button"))) { return; }
            // wait one tick: other submit handlers (validation) may cancel the submit
            setTimeout(function () {
                if (e.defaultPrevented) { return; }
                btn.classList.add("is-loading");
                btn.setAttribute("aria-busy", "true");
            }, 0);
        });

        // coming back with the browser's Back button must not leave a spinner behind
        window.addEventListener("pageshow", function (e) {
            if (!e.persisted) { return; }
            Array.prototype.forEach.call(d.querySelectorAll(".btn.is-loading, .button.is-loading"), function (b) {
                b.classList.remove("is-loading");
                b.removeAttribute("aria-busy");
            });
        });
    }

    function magneticHeroButtons() {
        if (!finePointer || reduceMotion) { return; }
        Array.prototype.forEach.call(d.querySelectorAll(".hero-actions .btn"), function (el) {
            el.addEventListener("pointermove", function (e) {
                var r = el.getBoundingClientRect();
                el.style.setProperty("--tx", ((e.clientX - r.left - r.width / 2) * 0.14).toFixed(1) + "px");
                el.style.setProperty("--ty", ((e.clientY - r.top - r.height / 2) * 0.22).toFixed(1) + "px");
            });
            el.addEventListener("pointerleave", function () {
                el.style.setProperty("--tx", "0px");
                el.style.setProperty("--ty", "0px");
            });
        });
    }

    function captchaRefreshMotion() {
        d.addEventListener("click", function (e) {
            var btn = e.target.closest && e.target.closest(".btn");
            if (!btn || !/^\s*refresh\s*$/i.test(btn.textContent || "")) { return; }
            var scope = btn.closest("form") || d;
            var img = scope.querySelector('img[alt*="CAPTCHA" i]');
            btn.classList.add("is-loading");
            if (img) { img.classList.add("is-swapping"); }
            setTimeout(function () {
                btn.classList.remove("is-loading");
                if (img) { img.classList.remove("is-swapping"); }
            }, 700);
        });
    }

    /* ---------- 4. Surfaces ---------- */
    function pointerEffects() {
        if (!finePointer || reduceMotion) { return; }
        var aura = d.querySelector(".aura-bg");
        var frame = 0, last = null;

        d.addEventListener("pointermove", function (e) {
            last = e;
            if (frame) { return; }
            frame = requestAnimationFrame(function () {
                frame = 0;
                var ev = last;
                var host = ev.target.closest && ev.target.closest(".panel, .card, .stat");
                if (host) {
                    var r = host.getBoundingClientRect();
                    host.style.setProperty("--mx", (ev.clientX - r.left) + "px");
                    host.style.setProperty("--my", (ev.clientY - r.top) + "px");
                }
                if (aura) {
                    aura.style.setProperty("--px", (ev.clientX / window.innerWidth - 0.5).toFixed(3));
                    aura.style.setProperty("--py", (ev.clientY / window.innerHeight - 0.5).toFixed(3));
                }
            });
        }, { passive: true });
    }

    function headerState() {
        var header = d.querySelector(".site-header");
        if (!header) { return; }
        function update() { header.classList.toggle("is-scrolled", window.scrollY > 8); }
        window.addEventListener("scroll", update, { passive: true });
        update();
    }

    /* ---------- 5. Details ---------- */
    function activeNav() {
        Array.prototype.forEach.call(d.querySelectorAll(".site-nav a"), function (a) {
            if (a.pathname === window.location.pathname) {
                a.classList.add("active");
                a.setAttribute("aria-current", "page");
            }
        });
    }

    function otpComplete() {
        d.addEventListener("input", function (e) {
            var el = e.target;
            if (!el || el.name !== "otp") { return; }
            el.classList.toggle("is-complete", /^\d{6}$/.test(el.value));
        });
    }

    /* Idle ring (dashboard): mirrors the inactivity rule (length comes from Admin > Settings).
       dashboard.html calls window.rhIdleRestart() whenever it really pings the server. */
    function idleRing() {
        var ring = d.querySelector("[data-idle-ring]");
        if (!ring) { return; }
        var warnTimer = 0;
        var warnMs = parseInt(ring.getAttribute("data-warn-ms"), 10) || 14 * 60 * 1000;
        window.rhIdleRestart = function () {
            ring.classList.remove("is-running", "is-warning");
            void ring.offsetWidth;                     // restart the CSS animation
            ring.classList.add("is-running");
            clearTimeout(warnTimer);
            warnTimer = setTimeout(function () { ring.classList.add("is-warning"); }, warnMs);
        };
        window.rhIdleRestart();
    }

    syncStage();
    rippleOnPress();
    loadingOnSubmit();
    captchaRefreshMotion();
    otpComplete();

    ready(function () {
        buildRail();
        forgetFlowIfLeft();
        magneticHeroButtons();
        pointerEffects();
        headerState();
        activeNav();
        idleRing();
    });
})();
