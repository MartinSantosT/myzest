// ============================================
// THEME.JS — Dark/Light Mode Toggle
// ============================================

import { T } from './i18n.js';

export function toggleTheme() {
    document.documentElement.classList.toggle('dark');
    updateThemeButton();
}

export function updateThemeButton() {
    const isDark = document.documentElement.classList.contains('dark');

    // Update settings modal toggle
    const settingsToggle = document.getElementById('settingsDarkToggle');
    if (settingsToggle) settingsToggle.checked = isDark;

    const settingsIcon = document.getElementById('settingsThemeIcon');
    if (settingsIcon) settingsIcon.className = isDark ? 'ph-fill ph-sun text-xl text-orange-500' : 'ph-fill ph-moon text-xl text-orange-500';

    const settingsLabel = document.getElementById('settingsThemeLabel');
    if (settingsLabel) settingsLabel.textContent = T(isDark ? 'settings.on' : 'settings.off');
}

// --- Collapsible settings sections ---
window.toggleSettingsSection = function(name) {
    const panel = document.getElementById('settingsPanel' + name.charAt(0).toUpperCase() + name.slice(1));
    const chevron = document.getElementById('settingsChevron' + name.charAt(0).toUpperCase() + name.slice(1));
    if (!panel) return;

    const isOpen = !panel.classList.contains('hidden');
    panel.classList.toggle('hidden');
    if (chevron) {
        chevron.style.transform = isOpen ? '' : 'rotate(180deg)';
    }
};

// --- Window Exposure (for inline onclick) ---
window.toggleTheme = toggleTheme;
window.updateThemeButton = updateThemeButton;
