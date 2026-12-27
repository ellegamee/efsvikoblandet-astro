# Beslutslogg — migrering WordPress → Astro/Tina (efsvikbolandet.se)

Datum: 2026-12-22. Status: design godkänd i sin helhet (avsnitt 1–3).
Källa till fakta: UpdraftPlus-backup analyserad i `updraft/` (gitignored), inventering i `updraft/inventory2.py`.

## Inledande underlag

- Repo: `efsvikoblandet-astro` — Astro + Tina starter med 9 färdiga block (Hero, Features, Stats, CTA, Testimonial, Callout, Content, Video, Split), Tina visual selector, global config (navigering, kontaktlänkar, logo, SEO).
- WordPress-innehåll som måste överleva: 24 sidor + 22 inlägg (mest nyhetsbrev med PDF-bilagor) + hela mediebiblioteket (~331 MB, bilder och ~100+ PDF:er).
- WordPress-innehåll som INTE ska migreras: 2 719 interna `hw_events` (tjänstgöringslistor, uthyrningar 2018–2026).
- Tillägg som behövs: nytt Calendar-block (iCal från Google Calendar), nytt Bibelord-block (bibeln.se-script), ev. nytt LinkCard-block (bildknappar).
- Bortfaller/WP-forms: WPForms installerat men aldrig använt (inga forms i publicerat innehåll → inget att migrera; ev. framtida kontaktformulär löses med statisk-tjänst tredjepart).
- Newsletter-plugin: inte migreras; nyhetsbrev lever som Tina-collection med filfält.
- Inloggningsskärm i kyrkans entré ("Visa post på skärmen vid ingången"): ur bruk → hoppas över.

## Beslut

| #   | Beslut                      | Val                                                                                              | Alternativ som avvisats                      |
| --- | --------------------------- | ------------------------------------------------------------------------------------------------ | -------------------------------------------- |
| 1   | Designapproach              | A — tema/blocksidor först, validerat mot verklig innehållsinventering                            | B (innehåll först), C (parallella spår)      |
| 2   | Datakälla                   | UpdraftPlus-backup redan analyserad (klar)                                                       | Live WP REST-export                          |
| 3   | Framtida evenemang          | Allt via Google Calendar (iCal)                                                                  | Migrera 2 719 interna event (raderas med WP) |
| 4   | Lobby-visning               | Ej i bruk → hoppas över                                                                          | Bygga event-visning som island               |
| 5   | WPForms / Newsletter-plugin | Hoppas över                                                                                      | Återuppbygga formulär                        |
| 6   | Kalender                    | Nytt Calendar-block, iCal, React island                                                          | Eget event-CPT i Tina                        |
| 7   | Redaktörsgrupp              | Icke-tekniska redaktörer via Tina                                                                | Git-baserad arbetsflow                       |
| 8   | Domän vid lansering         | WordPress tas bort helt, Astro/Tina tar över domänen                                             | Parallell drift                              |
| 9   | Ny designidentitet          | Samma identitet som Hemsida.pdf/efs.nu — blå bakgrund, men anpassad till existerande blocksystem | Piksel-perfekt kopia av WP                   |
