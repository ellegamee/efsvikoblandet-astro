import type { APIRoute } from 'astro';
import { parseIcs } from '../../lib/calendar';

export const prerender = false;

export const CACHE_HEADER = 'public, max-age=21600, stale-if-error=86400';

export const GET: APIRoute = async ({ request }) => {
  const url = new URL(request.url);
  const bust = url.searchParams.get('refresh') === '1';

  const icalUrl = import.meta.env.ICAL_URL;
  if (!icalUrl) {
    return new Response(JSON.stringify({ error: 'Calendar feed unavailable' }), {
      status: 502,
      headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' },
    });
  }

  try {
    const res = await fetch(icalUrl, bust ? { cache: 'no-store' as const } : {});
    if (!res.ok) throw new Error(String(res.status));
    const events = parseIcs(await res.text());
    return new Response(JSON.stringify({ events }), {
      headers: { 'Content-Type': 'application/json', 'Cache-Control': bust ? 'no-store' : CACHE_HEADER },
    });
  } catch {
    return new Response(JSON.stringify({ error: 'Calendar feed unavailable' }), {
      status: 502,
      headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' },
    });
  }
};
