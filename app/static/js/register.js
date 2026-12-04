/* =====================================================================
   RepairHub register wizard
   - shows one step at a time and checks that step before "Next"
   - the same rules the server enforces (routes.py > validate_registration)
     are mirrored here only to save the person a round trip; the server
     still decides, and its errors are shown on the step that owns the field
   - numbers (lengths, age, password rules) come from Admin > Settings via
     data-* attributes on the form, so nothing is hard-coded here
   ===================================================================== */
(function () {
    "use strict";

    var form = document.getElementById("registerForm");
    if (!form) { return; }

    var cfg = {
        passMin: parseInt(form.dataset.passMin, 10) || 8,
        passMax: parseInt(form.dataset.passMax, 10) || 64,
        passKinds: parseInt(form.dataset.passKinds, 10) || 3,
        userMin: parseInt(form.dataset.userMin, 10) || 6,
        userMax: parseInt(form.dataset.userMax, 10) || 20,
        nameMax: parseInt(form.dataset.nameMax, 10) || 50,
        minAge: parseInt(form.dataset.minAge, 10) || 0,
        captchaUrl: form.dataset.captchaUrl || "/captcha"
    };

    var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    function $(id) { return document.getElementById(id); }
    function all(root, sel) { return Array.prototype.slice.call(root.querySelectorAll(sel)); }

    var panels = all(form, ".wiz-panel");
    var stepItems = all(document, "#wizSteps li");
    var stepsList = $("wizSteps");
    var total = panels.length;
    var current = 0;                 // 0-based index of the visible step
    var captchaLoaded = false;

    var backBtn = $("wizBack"), nextBtn = $("wizNext"), submitBtn = $("wizSubmit");
    var loginHint = $("wizLogin"), countEl = $("wizCount"), msgEl = $("wizMsg");

    form.classList.add("wiz-js");

    /* ---------------------------------------------------------------
       Small helpers
       --------------------------------------------------------------- */
    function labelOf(el) {
        if (el.dataset && el.dataset.label) { return el.dataset.label; }
        var label = el.id ? document.querySelector('label[for="' + el.id + '"]') : null;
        if (!label) { return el.getAttribute("aria-label") || "This field"; }
        var clone = label.cloneNode(true);
        all(clone, ".req, .opt").forEach(function (n) { n.parentNode.removeChild(n); });
        return clone.textContent.replace(/\s+/g, " ").trim();
    }

    function titleWord(word) {
        return word.charAt(0).toUpperCase() + word.slice(1).toLowerCase();
    }

    function kindsIn(password) {
        return [/[a-z]/, /[A-Z]/, /[0-9]/, /[^A-Za-z0-9]/].filter(function (re) { return re.test(password); }).length;
    }

    function ageFrom(value) {
        var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value || "");
        if (!m) { return null; }
        var born = new Date(+m[1], +m[2] - 1, +m[3]);
        if (born.getFullYear() !== +m[1] || born.getMonth() !== +m[2] - 1 || born.getDate() !== +m[3]) { return null; }
        var now = new Date();
        var age = now.getFullYear() - born.getFullYear();
        var beforeBirthday = now.getMonth() < born.getMonth() ||
            (now.getMonth() === born.getMonth() && now.getDate() < born.getDate());
        return { age: beforeBirthday ? age - 1 : age, future: born > now };
    }

    /* ---------------------------------------------------------------
       Rules: each returns an error sentence, or "" when the value is fine.
       They only run on non-empty values; "required" is handled once, below.
       --------------------------------------------------------------- */
    function personName(label) {
        return function (v) {
            if (v.length < 2 || v.length > cfg.nameMax) { return label + " must contain 2 to " + cfg.nameMax + " characters."; }
            if (!/^[A-Za-z]+(?: [A-Za-z]+)*$/.test(v)) { return label + " must contain letters and single spaces only."; }
            if (v !== v.split(" ").map(titleWord).join(" ")) { return label + " must use Title Case."; }
            if (/(.)\1\1/i.test(v)) { return label + " cannot contain three identical letters in a row."; }
            return "";
        };
    }

    function place(label) {
        return function (v) {
            if (v.length < 2 || v.length > 50) { return label + " must contain 2 to 50 characters."; }
            if (!/^[A-Za-z]+(?:[ -][A-Za-z]+)*$/.test(v)) { return label + " may contain letters, single spaces and hyphens only."; }
            var ok = v.split(/[ -]/).every(function (w) {
                return w.charAt(0) === w.charAt(0).toUpperCase() && (w.length < 2 || w.slice(1) === w.slice(1).toLowerCase());
            });
            return ok ? "" : label + " must use Title Case.";
        };
    }

    function securityAnswer(v) {
        if (v.length < 2 || v.length > 50) { return "Answer must contain 2 to 50 characters."; }
        if (!/^[A-Za-z]+(?: [A-Za-z]+)*$/.test(v)) { return "Use letters and single spaces only."; }
        return "";
    }

    var RULES = {
        id_number: function (v) { return /^\d{4}-\d{4}$/.test(v) ? "" : "ID Number must follow the format 0000-0000."; },
        first_name: personName("First name"),
        middle_name: personName("Middle name"),
        family_name: personName("Family name"),
        extension_other: function (v, el) {
            if (el.hidden) { return ""; }
            return ["I", "II", "III", "IV", "IX", "X"].indexOf(v) > -1 ? "" : "Enter I, II, III, IV, IX or X.";
        },
        birthdate: function (v) {
            var r = ageFrom(v);
            if (!r) { return "Enter a valid birthdate."; }
            if (r.future) { return "Birthdate cannot be in the future."; }
            if (r.age < cfg.minAge) { return "You must be at least " + cfg.minAge + " years old to register."; }
            return "";
        },
        street: function (v) {
            return v.length >= 3 && v.length <= 50 && /^[A-Za-z0-9]+(?:[ -][A-Za-z0-9]+)*$/.test(v)
                ? "" : "Purok / Street: use 3–50 letters, numbers, single spaces and hyphens.";
        },
        barangay: place("Barangay"),
        city: place("Municipality / City"),
        province: place("Province"),
        country: place("Country"),
        zip_code: function (v) { return /^\d{4}$/.test(v) ? "" : "ZIP code must contain exactly 4 digits."; },
        email: function (v) {
            return v.length <= 100 && /^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$/.test(v)
                ? "" : "Enter a valid email address.";
        },
        username: function (v) {
            var re = new RegExp("^[A-Za-z][A-Za-z0-9]{" + (cfg.userMin - 1) + "," + (cfg.userMax - 1) + "}$");
            return re.test(v) ? "" : "Username must be " + cfg.userMin + "–" + cfg.userMax +
                " characters, start with a letter, and use only letters and numbers.";
        },
        register_password: function (v) {
            if (v.length < cfg.passMin || v.length > cfg.passMax) {
                return "Password must contain " + cfg.passMin + " to " + cfg.passMax + " characters.";
            }
            if (kindsIn(v) < cfg.passKinds) {
                return "Password needs at least " + cfg.passKinds + " of: uppercase, lowercase, numbers, symbols.";
            }
            return "";
        },
        confirm_password: function (v) {
            return v === $("register_password").value ? "" : "Passwords do not match.";
        },
        answer_1: securityAnswer,
        answer_2: securityAnswer,
        answer_3: securityAnswer,
        contact_number: function (v) { return /^09\d{9}$/.test(v) ? "" : "Contact number must have 11 digits and start with 09."; },
        captcha: function (v) { return v.length === 6 ? "" : "Type all 6 characters from the image."; }
    };

    /* Returns the message for one control ("" when it passes). */
    function problemWith(el) {
        if (el.hidden || el.disabled) { return ""; }
        var name = labelOf(el);
        var isCheck = el.type === "checkbox";
        var value = isCheck ? (el.checked ? "yes" : "") : (el.value || "").trim();

        if (!value) {
            if (!el.required) { return ""; }
            if (isCheck) { return "Agree to the Privacy Notice to create your account."; }
            if (el.id === "extension_other") { return "Enter I, II, III, IV, IX or X."; }
            if (el.tagName === "SELECT") { return "Choose an option for " + name + "."; }
            return name + " is required.";
        }
        var rule = RULES[el.id];
        return rule ? rule(value, el) : "";
    }

    /* ---------------------------------------------------------------
       Messages and field marking
       --------------------------------------------------------------- */
    function say(lines) {
        msgEl.textContent = "";
        (lines || []).forEach(function (line) {
            var div = document.createElement("div");
            div.textContent = line;
            msgEl.appendChild(div);
        });
    }

    function mark(el, bad) {
        el.classList.toggle("has-err", !!bad);
        if (bad) { el.setAttribute("aria-invalid", "true"); } else { el.removeAttribute("aria-invalid"); }
    }

    function controlsOf(panel) {
        return all(panel, "input, select").filter(function (el) { return el.type !== "hidden" && el.id !== "age"; });
    }

    /* Checks one step. Marks bad fields, shows up to two messages, focuses the first bad field. */
    function checkPanel(index, focus) {
        var bad = [];
        controlsOf(panels[index]).forEach(function (el) {
            var text = problemWith(el);
            mark(el, text);
            if (text) { bad.push({ el: el, text: text }); }
        });
        if (bad.length) {
            say([bad[0].text + (bad.length > 1 ? "  (+" + (bad.length - 1) + " more on this step)" : "")]);
            if (focus !== false) { bad[0].el.focus(); }
            return false;
        }
        say([]);
        return true;
    }

    /* ---------------------------------------------------------------
       Server errors: put each one on the step that owns the field
       --------------------------------------------------------------- */
    var STEP_OF = {
        "ID Number": 0, "First Name": 0, "Middle Name": 0, "Family Name": 0, "Name Extension": 0, "Birthdate": 0,
        "Purok / Street": 1, "Barangay": 1, "Municipality / City": 1, "Province": 1, "Country": 1, "ZIP Code": 1,
        "Email": 2, "Username": 2, "Password": 2, "Confirm Password": 2,
        "Security Question 1": 3, "Security Question 2": 3, "Security Question 3": 3,
        "Security Answer 1": 3, "Security Answer 2": 3, "Security Answer 3": 3, "Security Questions": 3,
        "Contact Number": 4, "Preferred Contact Method": 4,
        "CAPTCHA": 5, "Privacy Consent": 5
    };
    var FIELD_ID = {
        "ID Number": "id_number", "First Name": "first_name", "Middle Name": "middle_name", "Family Name": "family_name",
        "Name Extension": "name_extension", "Birthdate": "birthdate",
        "Purok / Street": "street", "Barangay": "barangay", "Municipality / City": "city", "Province": "province",
        "Country": "country", "ZIP Code": "zip_code",
        "Email": "email", "Username": "username", "Password": "register_password", "Confirm Password": "confirm_password",
        "Security Question 1": "question_1", "Security Question 2": "question_2", "Security Question 3": "question_3",
        "Security Answer 1": "answer_1", "Security Answer 2": "answer_2", "Security Answer 3": "answer_3",
        "Contact Number": "contact_number", "Preferred Contact Method": "preferred_contact_method",
        "CAPTCHA": "captcha", "Privacy Consent": "privacy_consent"
    };
    var serverErrors = {};           // step index -> [sentences]
    var serverFields = {};           // step index -> [control ids to outline]
    var serverList = $("wizServerErrors");

    if (serverList) {
        all(serverList, "li").forEach(function (li) {
            var field = li.getAttribute("data-field") || "";
            var step = STEP_OF.hasOwnProperty(field) ? STEP_OF[field] : total - 1;
            var span = li.querySelector("span");
            var text = (span ? span.textContent : li.textContent).replace(/\s+/g, " ").trim();
            // keep the field name unless the sentence already starts with it
            if (field && text.toLowerCase().indexOf(field.toLowerCase().split(" ")[0]) !== 0) { text = field + ": " + text; }
            (serverErrors[step] = serverErrors[step] || []).push(text);
            if (FIELD_ID[field]) { (serverFields[step] = serverFields[step] || []).push(FIELD_ID[field]); }
        });
        serverList.hidden = true;
    }

    function showServerErrors(index) {
        var list = serverErrors[index];
        if (!list || !list.length) { return false; }
        say([list[0] + (list.length > 1 ? "  (+" + (list.length - 1) + " more on this step)" : "")]);
        (serverFields[index] || []).forEach(function (id) { if ($(id)) { mark($(id), true); } });
        return true;
    }

    function clearServerErrors(index) {
        delete serverErrors[index];
        if (stepItems[index]) { stepItems[index].classList.remove("has-error"); }
    }

    /* ---------------------------------------------------------------
       Step navigation
       --------------------------------------------------------------- */
    function paint() {
        stepItems.forEach(function (li, i) {
            li.classList.toggle("is-current", i === current);
            li.classList.toggle("is-done", i < current && !(serverErrors[i] && serverErrors[i].length));
            li.classList.toggle("has-error", !!(serverErrors[i] && serverErrors[i].length) && i !== current);
            var btn = li.querySelector("button");
            if (i === current) { btn.setAttribute("aria-current", "step"); } else { btn.removeAttribute("aria-current"); }
            btn.disabled = !(i < current || (serverErrors[i] && serverErrors[i].length));
        });
        stepsList.style.setProperty("--p", String(current / (total - 1)));
        panels.forEach(function (panel, i) { panel.hidden = i !== current; });

        var last = current === total - 1;
        backBtn.hidden = current === 0;
        loginHint.hidden = current !== 0;
        nextBtn.hidden = last;
        submitBtn.hidden = !last;
        countEl.textContent = "Step " + (current + 1) + " of " + total;
    }

    function show(index, opts) {
        opts = opts || {};
        current = Math.max(0, Math.min(total - 1, index));
        paint();
        say([]);
        showServerErrors(current);

        var panel = panels[current];
        if (!reduceMotion) {
            panel.classList.remove("is-entering");
            void panel.offsetWidth;
            panel.classList.add("is-entering");
        }
        if (current === total - 1 && !captchaLoaded) { loadCaptcha(false); }

        if (opts.focus !== false) {
            var first = controlsOf(panel).filter(function (el) { return !el.hidden && !el.readOnly; })[0];
            if (first) { first.focus({ preventScroll: true }); }
        }
    }

    function next() {
        if (!checkPanel(current)) { return; }
        clearServerErrors(current);
        show(current + 1);
    }

    function back() {
        if (current > 0) { show(current - 1); }
    }

    nextBtn.addEventListener("click", next);
    backBtn.addEventListener("click", back);

    all(document, ".wiz-stepbtn").forEach(function (btn) {
        btn.addEventListener("click", function () {
            var target = parseInt(btn.getAttribute("data-go"), 10) - 1;
            if (btn.disabled || target === current) { return; }
            show(target);
        });
    });

    /* Enter moves forward instead of submitting half a form. */
    form.addEventListener("keydown", function (e) {
        if (e.key !== "Enter" || e.isComposing) { return; }
        var t = e.target;
        if (!t || t.tagName === "BUTTON" || t.tagName === "TEXTAREA" || t.tagName === "A") { return; }
        e.preventDefault();
        if (current === total - 1) { form.requestSubmit ? form.requestSubmit(submitBtn) : submitBtn.click(); }
        else { next(); }
    });

    /* On submit, every step must pass; jump to the first one that does not. */
    form.addEventListener("submit", function (e) {
        for (var i = 0; i < total; i++) {
            if (!checkPanel(i, false)) {
                e.preventDefault();
                show(i, { focus: false });
                checkPanel(i, true);
                return;
            }
        }
    });

    /* ---------------------------------------------------------------
       Live feedback while typing
       --------------------------------------------------------------- */
    form.addEventListener("input", function (e) {
        var el = e.target;
        if (el.classList && el.classList.contains("has-err") && !problemWith(el)) {
            mark(el, false);
            if (!controlsOf(panels[current]).some(function (c) { return c.classList.contains("has-err"); })) { say([]); }
        }
    });

    form.addEventListener("focusout", function (e) {
        var el = e.target;
        if (!el || !el.id || !RULES[el.id] || !(el.value || "").trim()) { return; }
        var text = problemWith(el);
        mark(el, text);
        if (text) { say([text]); }
    });

    /* ---------------------------------------------------------------
       Step 1 extras: name extension, age
       --------------------------------------------------------------- */
    var extSelect = $("name_extension"), extOther = $("extension_other");
    function syncExtension() {
        var other = extSelect.value === "Other";
        extOther.hidden = !other;
        extOther.required = other;
        if (!other) { extOther.value = ""; mark(extOther, false); }
    }
    extSelect.addEventListener("change", syncExtension);
    syncExtension();

    var birth = $("birthdate"), ageBox = $("age");
    var today = new Date();
    birth.max = today.getFullYear() + "-" + ("0" + (today.getMonth() + 1)).slice(-2) + "-" + ("0" + today.getDate()).slice(-2);
    function syncAge() {
        var r = ageFrom(birth.value);
        ageBox.value = r && !r.future && r.age >= 0 ? String(r.age) : "";
    }
    birth.addEventListener("input", syncAge);
    birth.addEventListener("change", syncAge);
    syncAge();

    /* ---------------------------------------------------------------
       Step 3 extras: strength meter, show/hide password
       --------------------------------------------------------------- */
    var pass = $("register_password"), confirmPass = $("confirm_password");
    var meter = $("passMeter"), strengthText = $("passStrength");
    var strengthBox = strengthText.closest(".wiz-strength");

    function syncStrength() {
        var v = pass.value, level = 0, label = "not entered";
        if (v) {
            var okLength = v.length >= cfg.passMin && v.length <= cfg.passMax;
            var kinds = kindsIn(v);
            if (okLength && kinds === 4) { level = 3; label = "strong"; }
            else if (okLength && kinds >= cfg.passKinds) { level = 2; label = "medium"; }
            else { level = 1; label = "weak"; }
        }
        meter.setAttribute("data-level", String(level));
        strengthBox.setAttribute("data-level", String(level));
        strengthText.textContent = "Strength: " + label;
    }
    pass.addEventListener("input", syncStrength);
    syncStrength();

    all(form, "[data-toggle-password]").forEach(function (btn) {
        btn.addEventListener("click", function () {
            var input = $(btn.getAttribute("data-toggle-password"));
            var show = input.type === "password";
            input.type = show ? "text" : "password";
            btn.textContent = show ? "Hide" : "Show";
            btn.setAttribute("aria-label", (show ? "Hide " : "Show ") + (input === pass ? "password" : "confirmation password"));
        });
    });

    /* ---------------------------------------------------------------
       Step 4 extra: the three questions must differ
       --------------------------------------------------------------- */
    var questionSelects = [1, 2, 3].map(function (n) { return $("question_" + n); });
    function syncQuestions() {
        var chosen = questionSelects.map(function (s) { return s.value; });
        questionSelects.forEach(function (select, i) {
            all(select, "option").forEach(function (option) {
                if (!option.value) { return; }
                option.disabled = chosen.some(function (value, j) { return j !== i && value === option.value; });
            });
        });
    }
    questionSelects.forEach(function (s) { s.addEventListener("change", syncQuestions); });
    syncQuestions();

    /* ---------------------------------------------------------------
       Step 6 extra: CAPTCHA is requested when the person gets here,
       so the image on screen always matches the answer the server holds
       --------------------------------------------------------------- */
    var captchaImg = $("captcha-image"), captchaInput = $("captcha");
    function loadCaptcha(clear) {
        captchaLoaded = true;
        captchaImg.src = cfg.captchaUrl + (cfg.captchaUrl.indexOf("?") > -1 ? "&" : "?") + "t=" + Date.now();
        if (clear) { captchaInput.value = ""; mark(captchaInput, false); }
    }
    $("refresh-captcha").addEventListener("click", function () {
        loadCaptcha(true);
        captchaInput.focus();
    });

    /* ---------------------------------------------------------------
       Start: on the first step, or on the first step the server complained about
       --------------------------------------------------------------- */
    var errorSteps = Object.keys(serverErrors).map(Number).sort(function (a, b) { return a - b; });
    show(errorSteps.length ? errorSteps[0] : 0, { focus: errorSteps.length > 0 });
})();
