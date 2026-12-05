// ============================================
// AUTH-ONBOARDING.JS  (self-contained, no deps)
// Shared logic for welcome.html, login.html, register.html,
// register_closed.html.
//
// 1. Detect language (localStorage or browser, matched against
//    /static/locales/index.json) and apply i18n from the locale files.
// 2. Fetch /api/instance-info to render conditional UI bits.
// 3. Handle form submission and store JWT on success.
// ============================================

(function () {
    "use strict";

    // S81 (v2.2.0): texts come from the same per-language files as the app:
    //   /static/locales/index.json   manifest (available languages)
    //   /static/locales/<code>.json  key -> text
    // Missing key -> English -> the key itself. Adding a language needs no code here.
    const LOCALES_BASE = "/static/locales/";
    const LOCALES_V = (function () {
        const m = document.querySelector('meta[name="zest-locales-v"]');
        const v = (m && m.content) || "";
        return v.indexOf("__") === 0 ? "" : v;
    })();
    let manifest = { default: "en", languages: [{ code: "en", name: "English" }] };
    const dicts = {};
    let lang = "en";

    function localeUrl(file) {
        return LOCALES_BASE + file + (LOCALES_V ? "?v=" + LOCALES_V : "");
    }
    function fetchJSON(file) {
        return fetch(localeUrl(file)).then(function (r) {
            if (!r.ok) throw new Error(file + ": HTTP " + r.status);
            return r.json();
        });
    }
    function readSaved() { try { return localStorage.getItem("zest_lang"); } catch (e) { return null; } }
    function writeSaved(v) { try { localStorage.setItem("zest_lang", v); } catch (e) {} }

    // Exact code first ("pt-BR" if it exists), then its base ("pt"); null if none.
    function matchLang(raw) {
        if (!raw || typeof raw !== "string") return null;
        const tag = raw.trim().replace("_", "-").toLowerCase();
        const codes = manifest.languages.map(function (l) { return l.code; });
        const exact = codes.find(function (c) { return c.toLowerCase() === tag; });
        if (exact) return exact;
        const base = tag.split("-")[0];
        return codes.find(function (c) { return c.toLowerCase() === base; }) || null;
    }
    function detectLang() {
        const saved = matchLang(readSaved());
        if (saved) return saved;
        const prefs = (navigator.languages && navigator.languages.length)
            ? navigator.languages : [navigator.language || "en"];
        for (let i = 0; i < prefs.length; i++) {
            const m = matchLang(prefs[i]);
            if (m) { writeSaved(m); return m; }
        }
        const fallback = matchLang(manifest.default) || "en";
        writeSaved(fallback);
        return fallback;
    }

    async function loadLocales() {
        const enP = fetchJSON("en.json").then(function (d) { dicts.en = d; }).catch(function () {});
        try {
            const m = await fetchJSON("index.json");
            if (m && Array.isArray(m.languages) && m.languages.length) manifest = m;
        } catch (e) { /* manifest unavailable: English only */ }
        lang = detectLang();
        const curP = lang === "en" ? null
            : fetchJSON(lang + ".json").then(function (d) { dicts[lang] = d; }).catch(function () {});
        await Promise.all([enP, curP]);
    }

    function t(key) {
        const cur = dicts[lang], en = dicts.en;
        return (cur && cur[key]) || (en && en[key]) || key;
    }

    function applyI18n() {
        document.documentElement.lang = lang;
        document.querySelectorAll("[data-i18n]").forEach(function (el) {
            const key = el.dataset.i18n;
            const v = t(key);
            if (v && v !== key) el.textContent = v;
        });
        document.documentElement.classList.remove("i18n-pending");
    }

    async function applyInstanceInfo() {
        try {
            const r = await fetch("/api/instance-info");
            if (!r.ok) return;
            const info = await r.json();
            const signupRow = document.getElementById("signupRow");
            if (signupRow && info.allow_public_registration) {
                signupRow.classList.remove("hidden");
            }
        } catch (e) { /* offline tolerated */ }
    }

    function showError(msg) {
        const el = document.getElementById("error");
        if (!el) return;
        el.textContent = msg;
        el.classList.remove("hidden");
    }
    function clearError() {
        const el = document.getElementById("error");
        if (!el) return;
        el.classList.add("hidden");
        el.textContent = "";
    }
    function setBusy(busy, busyKey) {
        const btn = document.getElementById("submitBtn");
        if (!btn) return;
        btn.disabled = busy;
        if (busy) {
            btn.textContent = t(busyKey);
        } else {
            const key = btn.dataset.i18n;
            btn.textContent = key ? t(key) : btn.textContent;
        }
    }

    function val(id) { const el = document.getElementById(id); return el ? el.value.trim() : ""; }

    async function postJson(url, payload) {
        const r = await fetch(url, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
        });
        const data = await r.json().catch(() => ({}));
        return { ok: r.ok, status: r.status, data };
    }

    function persistTokenAndGo(data) {
        if (data && data.access_token) {
            localStorage.setItem("zest_token", data.access_token);
        }
        window.location.href = "/app";
    }

    window.doWelcome = async function () {
        clearError();
        const name = val("name"), email = val("email");
        const p1 = val("password"), p2 = val("password2");
        if (!name || !email || !p1 || !p2) return showError(t("onb.errCompleteFields"));
        if (p1.length < 4) return showError(t("onb.errPasswordShort"));
        if (p1 !== p2) return showError(t("onb.errPasswordsMismatch"));
        setBusy(true, "onb.busyCreating");
        const r = await postJson("/auth/register", { name, email, password: p1, language: lang });
        setBusy(false);
        if (r.ok) return persistTokenAndGo(r.data);
        return showError((r.data && r.data.detail) || t("onb.errConnection"));
    };

    window.doLogin = async function () {
        clearError();
        const email = val("email"), password = val("password");
        if (!email || !password) return showError(t("onb.errCompleteFields"));
        setBusy(true, "onb.busyLoggingIn");
        const r = await postJson("/auth/login", { email, password });
        setBusy(false);
        if (r.ok) return persistTokenAndGo(r.data);
        if (r.status === 401) return showError(t("onb.errWrongCredentials"));
        return showError((r.data && r.data.detail) || t("onb.errConnection"));
    };

    window.doRegister = async function () {
        clearError();
        const name = val("name"), email = val("email");
        const p1 = val("password"), p2 = val("password2");
        if (!name || !email || !p1 || !p2) return showError(t("onb.errCompleteFields"));
        if (p1.length < 4) return showError(t("onb.errPasswordShort"));
        if (p1 !== p2) return showError(t("onb.errPasswordsMismatch"));
        setBusy(true, "onb.busyCreating");
        const r = await postJson("/auth/register", { name, email, password: p1, language: lang });
        setBusy(false);
        if (r.ok) return persistTokenAndGo(r.data);
        return showError((r.data && r.data.detail) || t("onb.errConnection"));
    };

    function onReady(fn) {
        if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", fn);
        else fn();
    }
    const localesReady = loadLocales();
    onReady(function () {
        applyInstanceInfo();
        localesReady.then(applyI18n, applyI18n);
    });
})();
