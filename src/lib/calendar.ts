// Pure iCal parsing + calendrical helpers shared by the /api/calendar route
// and the client-side calendar renderer. No IO here — feed fetching lives in
// the API routes, rendering in the component script.

export interface IcsEvent {
  start: string; // ISO 8601 (UTC), from DTSTART
  end: string | null; // ISO 8601 (UTC), from DTEND; null när allDay eller saknas
  allDay: boolean;
  summary: string;
  location: string;
}

export function unfold(ics: string): string[] {
  return ics.replace(/\r\n/g, '\n').replace(/\n /g, '').split('\n');
}

export function icsDate(value: string): { date: Date; allDay: boolean } | null {
  const m = /^(\d{4})(\d{2})(\d{2})(?:T(\d{2})(\d{2})(\d{2})(Z)?)/.exec(value);
  if (m) {
    const d = new Date(Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3]), Number(m[4]), Number(m[5]), Number(m[6])));
    // DTSTART utan Z och utan TZID är lokaltid; Google exporterar sv-tid med Z.
    return { date: d, allDay: false };
  }
  const d = /^(\d{4})(\d{2})(\d{2})$/.exec(value);
  if (d) return { date: new Date(Date.UTC(Number(d[1]), Number(d[2]) - 1, Number(d[3]))), allDay: true };
  return null;
}

export function parseIcs(ics: string): IcsEvent[] {
  const events: IcsEvent[] = [];
  let summary = '';
  let start: string | null = null;
  let end: string | null = null;
  let location = '';
  for (const line of unfold(ics)) {
    if (line.startsWith('BEGIN:VEVENT')) {
      summary = '';
      start = null;
      end = null;
      location = '';
    } else if (line.startsWith('END:VEVENT')) {
      const parsed = start ? icsDate(start) : null;
      if (parsed) {
        const endDate = end ? icsDate(end) : null;
        events.push({
          start: parsed.date.toISOString(),
          end: endDate?.date.toISOString() ?? null,
          allDay: parsed.allDay,
          summary: summary || '(ingen rubrik)',
          location
        });
      }
    } else if (line.startsWith('DTSTART:')) start = line.slice(8);
    else if (line.startsWith('DTEND:')) end = line.slice(6);
    else if (line.startsWith('SUMMARY:')) summary = line.slice(8);
    else if (line.startsWith('LOCATION:')) location = line.slice(9);
  }
  return events
    .filter((e) => new Date(e.start) >= new Date())
    .sort((a, b) => Date.parse(a.start) - Date.parse(b.start))
    .slice(0, 25);
}
