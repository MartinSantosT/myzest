// ============================================
// I18N.JS — Internationalization for Zest
// ============================================
// Pattern: T('key') returns the translated string
// Language stored in localStorage and synced to user profile
//
// S81: the texts live in one JSON file per language:
//   app/static/locales/index.json  → manifest (available languages)
//   app/static/locales/<code>.json → key → text
// Adding a language = adding its JSON + one line in the manifest. Nothing else.
//
// The dictionaries are loaded with a top-level await BEFORE this module finishes
// evaluating, so every module that imports T() (and app.js itself) runs only once
// the texts are in memory: T() stays synchronous. The page is kept hidden
// (html.i18n-pending, set inline in index.html) until the first translatePage(),
// so there is no flash of raw keys or of English→Spanish.
//
// Fallback: missing key in the current language → English → the key itself.
// ============================================

const LOCALES_BASE = '/static/locales/';

// Cache-buster: content hash of the locales folder, injected by the server into
// <meta name="zest-locales-v">. A text change produces a new URL, so it reaches
// returning users without clearing their cache.
const LOCALES_V = (() => {
    const v = document.querySelector('meta[name="zest-locales-v"]')?.content || '';
    return v.startsWith('__') ? '' : v;  // placeholder not replaced → no version
})();

let manifest = { default: 'en', languages: [{ code: 'en', name: 'English' }] };
const dicts = {};      // code → { key: text }
const pending = {};    // code → in-flight Promise
let currentLang = 'en';

function localeUrl(file) {
    return LOCALES_BASE + file + (LOCALES_V ? `?v=${LOCALES_V}` : '');
}

async function fetchJSON(file) {
    const res = await fetch(localeUrl(file), { credentials: 'same-origin' });
    if (!res.ok) throw new Error(`${file}: HTTP ${res.status}`);
    return res.json();
}

function loadDict(code) {
    if (dicts[code]) return Promise.resolve(dicts[code]);
    if (pending[code]) return pending[code];
    pending[code] = fetchJSON(`${code}.json`)
        .then(data => { dicts[code] = data; return data; })
        .catch(err => { console.warn(`[i18n] Could not load "${code}":`, err.message); return null; })
        .finally(() => { delete pending[code]; });
    return pending[code];
}

function readSaved() {
    try { return localStorage.getItem('zest_lang'); } catch (e) { return null; }
}

function writeSaved(lang) {
    try { localStorage.setItem('zest_lang', lang); } catch (e) {}
}

// Map any language tag to a language of the manifest:
// exact code first ("pt-BR" if it exists), then its base ("pt"). null if none.
function matchLang(raw) {
    if (!raw || typeof raw !== 'string') return null;
    const tag = raw.trim().replace('_', '-').toLowerCase();
    const codes = manifest.languages.map(l => l.code);
    const exact = codes.find(c => c.toLowerCase() === tag);
    if (exact) return exact;
    const base = tag.split('-')[0];
    return codes.find(c => c.toLowerCase() === base) || null;
}

// Detect browser language: if user hasn't chosen a language yet, use the browser's
// preferences, matched against the manifest; English by default.
function detectBrowserLang() {
    const saved = matchLang(readSaved());
    if (saved) return saved;

    // Detect from browser (ordered preference list)
    const prefs = (navigator.languages && navigator.languages.length)
        ? navigator.languages
        : [navigator.language || navigator.userLanguage || 'en'];
    let detected = null;
    for (const p of prefs) {
        detected = matchLang(p);
        if (detected) break;
    }
    detected = detected || matchLang(manifest.default) || 'en';

    // Save so detection only happens once
    writeSaved(detected);
    return detected;
}

// ─── BOOT: load manifest + dictionaries before any module uses T() ───
await (async function initI18n() {
    // Start English (the fallback) and the saved language right away, in parallel
    // with the manifest, so the common case costs a single round trip.
    loadDict('en');
    const saved = readSaved();
    if (saved && saved !== 'en' && /^[a-z]{2,3}(-[a-z0-9]{2,8})?$/i.test(saved)) loadDict(saved);

    try {
        const m = await fetchJSON('index.json');
        if (m && Array.isArray(m.languages) && m.languages.length) manifest = m;
    } catch (e) {
        console.warn('[i18n] Could not load the language manifest:', e.message);
    }

    currentLang = detectBrowserLang();
    await Promise.all([loadDict('en'), currentLang !== 'en' ? loadDict(currentLang) : null]);
})();

function whenDomReady(fn) {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', fn, { once: true });
    else fn();
}

export function getLang() {
    return currentLang;
}

// Available languages, from the manifest: [{ code, name }]
export function getLanguages() {
    return manifest.languages.slice();
}

export function setLang(lang) {
    const code = matchLang(lang);
    if (!code) {
        console.warn(`[i18n] Language not available: "${lang}"`);
        return Promise.resolve(currentLang);
    }
    currentLang = code;
    window.zestLang = code;
    writeSaved(code);
    translatePage();
    if (dicts[code]) return Promise.resolve(code);
    // Not loaded yet (e.g. the server says the user chose it on another device):
    // English covers the gap, and the page is re-rendered when it arrives.
    return loadDict(code).then(() => {
        if (currentLang === code) {
            translatePage();
            refreshDynamicUI();
        }
        return code;
    });
}

// Translate function with optional interpolation: T('key', { count: 5 })
export function T(key, params = {}) {
    const cur = dicts[currentLang];
    const en = dicts.en;
    let text = (cur && cur[key]) || (en && en[key]);
    if (text == null) {
        if (!(cur && key in cur) && !(en && key in en)) console.warn(`[i18n] Missing key: "${key}"`);
        return key;
    }
    // Replace {param} placeholders
    for (const [k, v] of Object.entries(params)) {
        text = text.replace(new RegExp(`\\{${k}\\}`, 'g'), v);
    }
    return text;
}

// Fill every language selector (<select data-lang-select>) from the manifest
function renderLangSelectors() {
    document.querySelectorAll('select[data-lang-select]').forEach(sel => {
        const codes = Array.from(sel.options).map(o => o.value).join('|');
        if (codes !== manifest.languages.map(l => l.code).join('|')) {
            sel.innerHTML = '';
            for (const l of manifest.languages) {
                const opt = document.createElement('option');
                opt.value = l.code;
                opt.textContent = l.name;
                // Native dropdown list: readable regardless of the select's own colors
                opt.style.color = '#111827';
                opt.style.backgroundColor = '#ffffff';
                sel.appendChild(opt);
            }
        }
        sel.value = currentLang;
    });
    const label = document.getElementById('settingsLangLabel');
    const current = manifest.languages.find(l => l.code === currentLang);
    if (label && current) label.textContent = current.name;
}

// Apply translations to all elements with data-i18n attribute
export function translatePage() {
    document.querySelectorAll('[data-i18n]').forEach(el => {
        const key = el.getAttribute('data-i18n');
        el.textContent = T(key);
    });
    document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
        const key = el.getAttribute('data-i18n-placeholder');
        el.placeholder = T(key);
    });
    document.querySelectorAll('[data-i18n-title]').forEach(el => {
        const key = el.getAttribute('data-i18n-title');
        el.title = T(key);
    });
    document.querySelectorAll('[data-i18n-html]').forEach(el => {
        const key = el.getAttribute('data-i18n-html');
        el.innerHTML = T(key);
    });
    document.documentElement.lang = currentLang;
    renderLangSelectors();
}

// Re-render the parts of the UI that are built dynamically with T()
function refreshDynamicUI() {
    // Re-render dynamic views that are currently visible
    if (window.loadRecipes && document.getElementById('viewRecipes') && !document.getElementById('viewRecipes').classList.contains('hidden')) {
        if (window.applyFilters) window.applyFilters();
    }

    // Re-populate filter dropdowns (they are built dynamically)
    if (window.populateCategoryFilter) window.populateCategoryFilter();
    if (window.populateTagFilter) window.populateTagFilter();

    // Re-render rating filter
    const ratingFilter = document.getElementById('ratingFilter');
    if (ratingFilter) {
        const currentVal = ratingFilter.value;
        ratingFilter.innerHTML = `
            <option value="">${T('filter.allRatings')}</option>
            <option value="5">⭐⭐⭐⭐⭐ (5 ${T('filter.stars')})</option>
            <option value="4">⭐⭐⭐⭐ (4 ${T('filter.stars')})</option>
            <option value="3">⭐⭐⭐ (3 ${T('filter.stars')})</option>
            <option value="2">⭐⭐ (2 ${T('filter.stars')})</option>
            <option value="1">⭐ (1 ${T('filter.star')})</option>
            <option value="0">${T('filter.unrated')}</option>
        `;
        ratingFilter.value = currentVal;
    }

    // Re-render cookbooks if visible
    if (window.loadCookbooks && document.getElementById('viewCookbooks') && !document.getElementById('viewCookbooks').classList.contains('hidden')) {
        window.loadCookbooks();
    }

    // Re-render catalog if visible
    if (window.loadCatalog && document.getElementById('viewCatalog') && !document.getElementById('viewCatalog').classList.contains('hidden')) {
        window.loadCatalog();
    }
}

// Change the app language from the UI (Settings selector): manual choice
export async function changeAppLang(newLang) {
    const code = matchLang(newLang);
    if (!code) return;
    await setLang(code);

    // Self-hosted: the choice lives in this browser (localStorage). The example
    // recipes are seeded once, in the language used at sign-up.

    refreshDynamicUI();
}

// Legacy toggle (pre-S81 ES/EN button): moves to the next language of the manifest
export function toggleAppLang() {
    const codes = manifest.languages.map(l => l.code);
    const next = codes[(codes.indexOf(currentLang) + 1) % codes.length];
    return changeAppLang(next);
}

// Init language selectors on page load
export function initLangButton() {
    renderLangSelectors();
}

// First paint: translate, then reveal the page (hidden by html.i18n-pending)
whenDomReady(() => {
    translatePage();
    document.documentElement.classList.remove('i18n-pending');
});

// Expose globally for inline handlers and non-module code
window.T = T;
window.getLang = getLang;
window.setLang = setLang;
window.getLanguages = getLanguages;
window.translatePage = translatePage;
window.changeAppLang = changeAppLang;
window.toggleAppLang = toggleAppLang;
window.initLangButton = initLangButton;
window.zestLang = currentLang;

// Re-export for module use
export default { T, getLang, setLang, getLanguages, translatePage, changeAppLang, toggleAppLang, initLangButton };
