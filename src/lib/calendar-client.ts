// Browser-side helpers shared by the calendar blocks: localStorage cache of
// the last good /api/calendar response and a fetch with ?refresh=1 support.
import type { IcsEvent } from './calendar';

const CACHE_KEY = 'calendar:events';

export function cachedEvents(): IcsEvent[] | null {
  try {
    const raw = localStorage.getItem(CACHE_KEY);
    const parsed = raw ? JSON.parse(raw) : null;
    return Array.isArray(parsed?.events) ? parsed.events : null;
  } catch {
    return null;
  }
}

export function saveEvents(events: IcsEvent[]): void {
  try {
    localStorage.setItem(CACHE_KEY, JSON.stringify({ events, savedAt: Date.now() }));
  } catch {
    /* full/blocked storage — rendering still works */
  }
}

export function calendarUrl(bust: boolean): string {
  return bust ? '/api/calendar?refresh=1' : '/api/calendar';
}

export function shouldBust(): boolean {
  return new URLSearchParams(window.location.search).get('refresh') === '1';
}
