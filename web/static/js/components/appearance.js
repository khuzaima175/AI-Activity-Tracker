/**
 * Theme, Curated Palette, Accent & Atmospheric Backdrop Controller.
 * Zero-loop GPU compositing with automatic pause when hidden or unfocused.
 */

export const ACCENT_TOKENS = {
  violet: {
    label: 'Indigo',
    hex: '#5E6AD2',
    hover: '#6E79E0',
    soft: 'rgba(94, 106, 210, 0.14)',
    border: 'rgba(94, 106, 210, 0.36)',
  },
  blue: {
    label: 'Arctic Blue',
    hex: '#2878D0',
    hover: '#3B89DF',
    soft: 'rgba(40, 120, 208, 0.15)',
    border: 'rgba(40, 120, 208, 0.38)',
  },
  teal: {
    label: 'Emerald',
    hex: '#128477',
    hover: '#199A8B',
    soft: 'rgba(18, 132, 119, 0.16)',
    border: 'rgba(18, 132, 119, 0.38)',
  },
  amber: {
    label: 'Amber',
    hex: '#D48A3B',
    hover: '#E09A4E',
    soft: 'rgba(212, 138, 59, 0.15)',
    border: 'rgba(212, 138, 59, 0.38)',
  },
  slate: {
    label: 'Silver',
    hex: '#7E8CA0',
    hover: '#919FB3',
    soft: 'rgba(126, 140, 160, 0.15)',
    border: 'rgba(126, 140, 160, 0.36)',
  },
};

export const PALETTE_OPTIONS = [
  { id: 'obsidian', label: 'Obsidian' },
  { id: 'warm-stone', label: 'Warm Stone' },
  { id: 'arctic-slate', label: 'Arctic Slate' },
  { id: 'pine-carbon', label: 'Pine Carbon' },
];

export const BACKDROP_OPTIONS = [
  { id: 'alpine-dusk', label: 'Alpine Dusk', url: '/static/img/backdrops/alpine-dusk.webp' },
  { id: 'obsidian-dunes', label: 'Obsidian Dunes', url: '/static/img/backdrops/obsidian-dunes.webp' },
  { id: 'cedar-mist', label: 'Cedar Mist', url: '/static/img/backdrops/cedar-mist.webp' },
  { id: 'none', label: 'Clean Studio (None)', url: '' },
];

export const APPEARANCE_PRESETS = [
  {
    id: 'alpine-indigo',
    label: 'Alpine Indigo',
    swatch: '#5E6AD2',
    palette: 'obsidian',
    accent: 'violet',
    backdrop: 'alpine-dusk',
  },
  {
    id: 'obsidian-amber',
    label: 'Obsidian Amber',
    swatch: '#D48A3B',
    palette: 'warm-stone',
    accent: 'amber',
    backdrop: 'obsidian-dunes',
  },
  {
    id: 'cedar-emerald',
    label: 'Cedar Emerald',
    swatch: '#128477',
    palette: 'pine-carbon',
    accent: 'teal',
    backdrop: 'cedar-mist',
  },
  {
    id: 'arctic-blue',
    label: 'Arctic Blue',
    swatch: '#2878D0',
    palette: 'arctic-slate',
    accent: 'blue',
    backdrop: 'alpine-dusk',
  },
  {
    id: 'clean-studio',
    label: 'Clean Studio',
    swatch: '#7E8CA0',
    palette: 'obsidian',
    accent: 'violet',
    backdrop: 'none',
  },
];

let activeBackdropId = null;
let activeLayerKey = 'a';
let backdropLoadToken = 0;
let cleanupTimer = null;

function resolveBackdropUrl(backdropId) {
  const found = BACKDROP_OPTIONS.find((b) => b.id === backdropId);
  return found ? found.url : '';
}

function updateBackdropScene(backdropId) {
  const scene = document.getElementById('ambientScene');
  if (!scene) return;

  const layerA = scene.querySelector('[data-layer="a"]');
  const layerB = scene.querySelector('[data-layer="b"]');
  if (!layerA || !layerB) return;

  if (backdropId === activeBackdropId) return;
  activeBackdropId = backdropId;

  const token = ++backdropLoadToken;
  clearTimeout(cleanupTimer);

  const url = resolveBackdropUrl(backdropId);
  if (!url) {
    layerA.classList.remove('is-active');
    layerB.classList.remove('is-active');
    cleanupTimer = setTimeout(() => {
      if (token !== backdropLoadToken) return;
      layerA.style.backgroundImage = '';
      layerB.style.backgroundImage = '';
    }, 520);
    return;
  }

  const loader = new Image();
  loader.decoding = 'async';
  loader.onload = () => {
    if (token !== backdropLoadToken) return;
    const nextKey = activeLayerKey === 'a' ? 'b' : 'a';
    const nextLayer = nextKey === 'a' ? layerA : layerB;
    const prevLayer = nextKey === 'a' ? layerB : layerA;

    nextLayer.style.backgroundImage = `url("${url}")`;
    void nextLayer.offsetWidth;
    nextLayer.classList.add('is-active');
    prevLayer.classList.remove('is-active');
    activeLayerKey = nextKey;

    cleanupTimer = setTimeout(() => {
      if (token !== backdropLoadToken) return;
      prevLayer.style.backgroundImage = '';
    }, 520);
  };
  loader.src = url;
}

export function getAppearance() {
  const theme = localStorage.getItem('agy_theme') || 'dark';
  const palette = localStorage.getItem('agy_palette') || 'obsidian';
  const accent = localStorage.getItem('agy_accent') || 'violet';
  const backdrop = localStorage.getItem('agy_backdrop') || 'alpine-dusk';
  const motion = localStorage.getItem('agy_motion') || 'still';
  return { theme, palette, accent, backdrop, motion };
}

export function setAppearance(patch = {}) {
  if (patch.theme !== undefined) localStorage.setItem('agy_theme', patch.theme);
  if (patch.palette !== undefined) localStorage.setItem('agy_palette', patch.palette);
  if (patch.accent !== undefined) localStorage.setItem('agy_accent', patch.accent);
  if (patch.backdrop !== undefined) localStorage.setItem('agy_backdrop', patch.backdrop);
  if (patch.motion !== undefined) localStorage.setItem('agy_motion', patch.motion);
  applyAppearance();
}

export function applyPreset(presetId) {
  const preset = APPEARANCE_PRESETS.find((p) => p.id === presetId);
  if (!preset) return;
  const current = getAppearance();
  setAppearance({
    theme: current.theme === 'light' ? 'dark' : current.theme,
    palette: preset.palette,
    accent: preset.accent,
    backdrop: preset.backdrop,
  });
}

export function applyAppearance() {
  const { theme, palette, accent, backdrop, motion } = getAppearance();
  const resolvedTheme =
    theme === 'system'
      ? (matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark')
      : theme;

  const root = document.documentElement;
  root.dataset.theme = resolvedTheme;
  root.dataset.palette = PALETTE_OPTIONS.some((p) => p.id === palette) ? palette : 'obsidian';
  root.dataset.backdrop = BACKDROP_OPTIONS.some((b) => b.id === backdrop) ? backdrop : 'alpine-dusk';
  root.dataset.motion = motion === 'still' ? 'still' : 'ambient';

  const tok = ACCENT_TOKENS[accent] || ACCENT_TOKENS.violet;
  root.style.setProperty('--accent', tok.hex);
  root.style.setProperty('--accent-hover', tok.hover);
  root.style.setProperty('--accent-soft', tok.soft);
  root.style.setProperty('--accent-border', tok.border);
  root.style.setProperty('--flow-deep', tok.hex);

  updateBackdropScene(root.dataset.backdrop);
  window.dispatchEvent(new CustomEvent('agy:appearancechange', { detail: { theme, resolvedTheme, palette: root.dataset.palette, accent, backdrop: root.dataset.backdrop, motion: root.dataset.motion } }));
}

function syncMotionPauseState() {
  const paused = document.hidden || !document.hasFocus();
  document.documentElement.dataset.motionPaused = paused ? 'true' : 'false';
}

export function initAppearance() {
  applyAppearance();
  syncMotionPauseState();

  matchMedia('(prefers-color-scheme: light)').addEventListener('change', applyAppearance);
  document.addEventListener('visibilitychange', syncMotionPauseState);
  window.addEventListener('blur', syncMotionPauseState);
  window.addEventListener('focus', syncMotionPauseState);
}
