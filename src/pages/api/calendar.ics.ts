import type { APIRoute } from 'astro';

export const prerender = false;

// Proxies the raw .ics feed so visitors can download/import the calendar
// without exposing the upstream ICAL_URL.
export const GET: APIRoute = async () => {
  const icalUrl = import.meta.env.ICAL_URL;
  if (!icalUrl) {
    return new Response(JSON.stringify({ error: 'Calendar feed unavailable' }), {
      status: 502,
      headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' },
    });
  }

  try {
    const res = await fetch(icalUrl);
    if (!res.ok) throw new Error(String(res.status));
    return new Response(await res.arrayBuffer(), {
      headers: {
        'Content-Type': 'text/calendar; charset=utf-8',
        'Content-Disposition': 'attachment; filename="calendar.ics"',
        'Cache-Control': 'public, max-age=21600, stale-if-error=86400',
      },
    });
  } catch {
    return new Response(JSON.stringify({ error: 'Calendar feed unavailable' }), {
      status: 502,
      headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' },
    });
  }
};
