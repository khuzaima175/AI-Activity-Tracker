/**
 * Reactive State Store with pub/sub event bus.
 */

export const CATEGORY_META = {
  'Code & Engineering': {
    icon: 'code',
    colorVar: 'var(--cat-code)',
    hex: '#5B8DEF',
  },
  'Gaming': {
    icon: 'gamepad',
    colorVar: 'var(--cat-game)',
    hex: '#9F8AEA',
  },
  'Media & Streaming': {
    icon: 'play',
    colorVar: 'var(--cat-media)',
    hex: '#E0915C',
  },
  'Browsing & Research': {
    icon: 'globe',
    colorVar: 'var(--cat-browse)',
    hex: '#46B09A',
  },
  'Communication': {
    icon: 'message',
    colorVar: 'var(--cat-comm)',
    hex: '#D9B45B',
  },
  'Offline / Rest': {
    icon: 'coffee',
    colorVar: 'var(--cat-rest)',
    hex: '#6B7280',
  },
  'Utilities & Downloads': {
    icon: 'wrench',
    colorVar: 'var(--accent)',
    hex: '#5E6AD2',
  },
  'Other / Apps': {
    icon: 'activity',
    colorVar: 'var(--text-3)',
    hex: '#62626E',
  },
  'System': {
    icon: 'power',
    colorVar: 'var(--cat-system)',
    hex: '#565660',
  },
};

export function getCategoryMeta(categoryName) {
  return (
    CATEGORY_META[categoryName] || {
      icon: 'activity',
      colorVar: 'var(--accent)',
      hex: '#5E6AD2',
    }
  );
}

import { renderIconSvg } from './icons.js';

export function renderIcon(name, className = 'icon', style = '') {
  return renderIconSvg(name, className, style);
}

class AppStore {
  constructor() {
    this.state = {
      selectedDate: 'today',
      availableDates: [],
      statusData: null,
      timelineData: null,
      auditReport: null,
      connectionState: 'connecting',
      isAuditing: false,
      isDrawerOpen: false,
      isSettingsOpen: false,
      activeCategoryFilter: null,
      activeAppFilter: null,
      timelineDensity: localStorage.getItem('agy_timeline_density') || 'comfortable',
      activeNavRoute: 'today',
      toast: null,
    };
    this.listeners = new Set();
  }

  getState() {
    return this.state;
  }

  setState(partial) {
    this.state = { ...this.state, ...partial };
    this.notify();
  }

  subscribe(listener) {
    this.listeners.add(listener);
    // Call immediately with current state
    listener(this.state);
    return () => this.listeners.delete(listener);
  }

  notify() {
    for (const listener of this.listeners) {
      try {
        listener(this.state);
      } catch (e) {
        console.error('[Store] Listener error:', e);
      }
    }
  }

  showToast(message, type = 'ok') {
    this.setState({
      toast: {
        id: Date.now(),
        message,
        type,
      },
    });
  }
}

export const store = new AppStore();
