# Design — Migrering WordPress → Astro/Tina samt ny visuell identitet (efsvikbolandet.se)

Datum: 2026-12-22. Följer delbeslutsloggen i `docs/decisions-wordpress-to-astro.md`.

## Bakgrund / Problem

efsvikbolandet.se drivs i WordPress (Astra, ACF Pro, Google Calendar Events, Newsletter-plugin). Föreningen vill flytta all publik webbside-innehåll till det befintliga Astro + Tina-repot samtidigt som sajten får en ny visuell identitet: blå bakgrund enligt `Hemsida.pdf`, inspirerad av efs.nu. WordPress tas bort helt; Astro/Tina tar över domänen.

## Nuläge

- Repot är en fungerande Astro + Tina starter: 9 block (Hero, Features, Stats, CTA, Testimonial, Callout, Content, Video, Split) med Tina visual selector, renderingspipeline i `src/components/blocks/Blocks.astro`, global config (`tina/collections/global-config.ts`: nav, kontaktlänkar, logo, SEO).
- UpdraftPlus-backupen analyserad i `updraft/` (gitignored). Importerbar parser: `updraft/inventory2.py` (sqlglot-baserad).

## Innehållsinventering (från backup)

- 24 sidor + 22 inlägg — inläggen är i princip Nyhetsbrev med PDF-bilagor.
- Mediebibliotek ~331 MB (bilder + ~100+ PDF).
- 2 719 interna `hw_events` (tjänstgöring/uthyrning 2018–2026) — migreras INTE; framtida event sköts via Google Calendar (iCal).
- Entré-skärm ("Visa post på skärmen vid ingången"): ur bruk → hoppas över.
- WPForms: installerat men oanvänt → inget formulär att migrera.
- Newsletter-plugin: nyhetsbrev lever som inlägg med PDF → Tina-collection.
- WP-specifika inbäddningar som ersätts: `[calendar id="9900"]`, iframe till kalender.efsvikbolandet.se, bibeln.se syndikering-script ("Dagens bibelord").

## Antaganden

- Alla befintliga sidayoutlayar kan täckas av nuvarande 9 block + de 3 nya nedan; inget WP-plugin-kritiskt funktionsbehov återstår.
- Redaktörer är icke-tekniska; allt ska gå att redigera i Tina.
- Hosting: Cloudflare (wrangler.jsonc finns), Tina Cloud som CMS.
- Svenska datum/praktik: Europe/Stockholm, ISO-vecka, enligt projektets regler.

## Design

### 1. Tema & blockstyling

- Centrala design-tokens i SCSS (`src/styles`): färger, typografi, spacing — blått/efs-identitet enligt Hemsida.pdf. Mobile-first, BEM, stylelint/biome-kompatibelt.
- Alla block delar gemensam bas: padding, max-width, samt två Tina-fält per block — `background` (blå/vit/bild med overlay) och `tone` (mörk-text-på-ljus / ljus-text-på-mörk). Redaktören väljer per sektion.
- Schemashape för befintliga block ändras inte (nytt fält läggs till) → befintligt innehåll fortsätter byggas under ombyggnaden.
- `ConstellationDivider` mellan block ersätts med konfigurerbar delare i global config.

### 2. Nya block

- **Calendar**: Tina-block (`.ics`-URL + visningsval). Renderas som island; fallback-text om feed ej nås.
- **Bibelord**: dagligt bibelord via bibeln.se, isolerat island så scriptet inte påverkar övriga sidan.
- **LinkCard**: bildbricka med rubrik + länk (ersätter WP:s bildknappar; återanvänds för nyhetsbrev/kartor/kalendervy).

### 3. Innehållspipeline (engångs-script)

- `updraft/inventory2.py` vidareutvecklas till export-script (t.ex. `scripts/export-wp.py`).
- Gutenberg-block mappas till Tina-block-JSON: cover→Hero, headings/paragrafer→Content, kolumner→Split, bildknappar→LinkCard, `[calendar]`→Calendar, filinlägg→nyhetsbrev-poster.
- Media kopieras från `updraft/extracted/...uploads/` till `public/` med filnamnet orört; alla `efsvikbolandet.se/wp-content/uploads/...`-URL:er skrivs om i exporterad MDX.
- Ny Tina-collection `nyhetsbrev`: titel, datum, PDF-fil.
- Redirects: gamla WP-slugs → nya slugs oförändrade; `public/_redirects` (Cloudflare-format) genereras.
- Allt som inte mappas exporteras som Content-block med HTML bevarat; export-scriptet redovisar omappade fall — inget släpps tyst på golvet.

### 4. Felhantering & semantik

- iCal ej tillgänglig → elegant fallback-block (inte trasig sida).
- Bild som saknas → element hoppas över med byggtavarning och listas i exportrapport.
- Semantik: endast Hero renderar `h1`; övriga block `h2`+. Korrigerar WP:s rubriktrafik.

### 5. Test & validering

- Export-scriptet enhetstestas med små fixeringar (cover-sida, nyhetsbrev-inlägg, kolumnsida).
- Efter migrering: alla gamla WP-URL:er returnerar 200 via redirect (aserras mot exporterade slugs).
- Responsivitetstest + Lighthouse (befintliga pr-check-responsive/pr-lighthouse-verktyg) på nyckelsidor pre-launch.
- WCAG 2.1 AA-granskning krävs innan domän-cutover.

### 6. Lanseringsordning (roadmap)

1. Tema/tokens + block-options i Tina (avsnitt 1).
2. Nya block: Calendar, Bibelord, LinkCard (avsnitt 2).
3. Kör verklig export; granskning av innehållsansvarig i Tina.
4. Redirects + QA (a11y, Lighthouse, redirects).
5. Domän-cutover, WordPress pensioneras.
