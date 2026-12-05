// ============================================
// VIEWS.JS — View Navigation System
// ============================================

import * as state from './state.js';
import { applyFilters } from './recipeFilters.js';
import { renderShoppingList } from './shoppingList.js';
import { loadCookbooks } from './cookbooks.js';
import { loadMemories } from './memories.js';

// S73: the SPA scroll lives on the shared #mainContainer, so navigating
// list→detail kept the previous scroll position and the recipe detail opened
// scrolled mid-page. We reset detail/sub-views to the top, while preserving the
// recipes list scroll position so "back to list" returns where the user was.
let _recipesScroll = 0;

export function showView(view) {
    const mainContainer = document.getElementById('mainContainer');
    // Remember the recipes list scroll position before we navigate away from it.
    if (mainContainer && !document.getElementById('viewRecipes').classList.contains('hidden')) {
        _recipesScroll = mainContainer.scrollTop;
    }

    // Auto-close sidebar on mobile when switching views
    if (window.innerWidth < 768) {
        const sidebar = document.getElementById('sidebar');
        const overlay = document.getElementById('sidebarOverlay');
        if (sidebar && sidebar.classList.contains('sidebar-expanded')) {
            sidebar.classList.remove('sidebar-expanded');
            sidebar.classList.add('sidebar-collapsed');
            if (overlay) overlay.classList.add('hidden');
        }
    }

    // Hide all views
    document.getElementById('viewRecipes').classList.add('hidden');
    document.getElementById('viewCalculator').classList.add('hidden');
    document.getElementById('viewWhatToCook').classList.add('hidden');
    document.getElementById('viewShoppingList').classList.add('hidden');
    document.getElementById('viewCookbooks').classList.add('hidden');
    document.getElementById('viewCookbookDetail').classList.add('hidden');
    document.getElementById('viewScraper').classList.add('hidden');
    document.getElementById('viewMemories').classList.add('hidden');
    document.getElementById('viewMemoryDetail').classList.add('hidden');
    document.getElementById('viewPlanner').classList.add('hidden');
    document.getElementById('viewRecipeDetail').classList.add('hidden');

    // Clear active nav
    document.querySelectorAll('.nav-item').forEach(item => item.classList.remove('active'));

    // Header: always visible (has hamburger on mobile)
    // Filters: only visible in recipe views
    const header = document.getElementById('appHeader');
    const filters = document.getElementById('headerFilters');

    if (view === 'calculator') {
        document.getElementById('viewCalculator').classList.remove('hidden');
        document.getElementById('navCalculator').classList.add('active');
        filters.classList.add('hidden');
    } else if (view === 'whatToCook') {
        document.getElementById('viewWhatToCook').classList.remove('hidden');
        document.getElementById('navWhatToCook').classList.add('active');
        filters.classList.add('hidden');
    } else if (view === 'shoppingList') {
        document.getElementById('viewShoppingList').classList.remove('hidden');
        document.getElementById('navShoppingList').classList.add('active');
        filters.classList.add('hidden');
        renderShoppingList();
    } else if (view === 'cookbooks') {
        document.getElementById('viewCookbooks').classList.remove('hidden');
        document.getElementById('navCookbooks').classList.add('active');
        filters.classList.add('hidden');
        loadCookbooks();
    } else if (view === 'cookbookDetail') {
        document.getElementById('viewCookbookDetail').classList.remove('hidden');
        document.getElementById('navCookbooks').classList.add('active');
        filters.classList.add('hidden');
    } else if (view === 'memories') {
        document.getElementById('viewMemories').classList.remove('hidden');
        document.getElementById('navMemories').classList.add('active');
        filters.classList.add('hidden');
        loadMemories();
    } else if (view === 'memoryDetail') {
        document.getElementById('viewMemoryDetail').classList.remove('hidden');
        document.getElementById('navMemories').classList.add('active');
        filters.classList.add('hidden');
    } else if (view === 'scraper') {
        document.getElementById('viewScraper').classList.remove('hidden');
        document.getElementById('navScraper').classList.add('active');
        filters.classList.add('hidden');
    } else if (view === 'planner') {
        document.getElementById('viewPlanner').classList.remove('hidden');
        filters.classList.add('hidden');
    } else if (view === 'recipeDetail') {
        document.getElementById('viewRecipeDetail').classList.remove('hidden');
        filters.classList.add('hidden');
    } else {
        document.getElementById('viewRecipes').classList.remove('hidden');
        filters.classList.remove('hidden');

        if (view === 'favorites') {
            document.getElementById('navFavorites').classList.add('active');
        } else {
            const allNav = document.querySelector('.nav-item[onclick="filterByView(\'all\')"]');
            if (allNav) allNav.classList.add('active');
        }
    }

    // Scroll handling: detail/sub-views always start at the top; the recipes list
    // restores its previous scroll position so "back to list" keeps the user's place.
    if (mainContainer) {
        const recipesList = (view !== 'recipeDetail' && view !== 'memoryDetail'
            && view !== 'cookbookDetail' && view !== 'scraper' && view !== 'planner'
            && view !== 'calculator' && view !== 'whatToCook' && view !== 'shoppingList'
            && view !== 'cookbooks' && view !== 'memories' && view !== 'catalog');
        mainContainer.scrollTop = recipesList ? _recipesScroll : 0;
    }
}

export function filterByView(view) {
    state.setCurrentView(view);
    showView(view);
    applyFilters();
}

// --- Window Exposure ---
window.showView = showView;
window.filterByView = filterByView;
