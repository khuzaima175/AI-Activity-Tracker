/**
 * Reactive State Store with pub/sub event bus.
 */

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
    // Call immediately with initial state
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
}

export const store = new AppStore();
