import type { TinaField } from 'tinacms';

// TinaField = schema field (from @tinacms/schema-tools). The Toolkit's own
// 'Field' export is the legacy runtime field and triggers type errors when
// mixed into Template schemas.

/**
 * Shared "styling" fields injected into every block template so the editor can
 * pick a background per section. Tone (text colour) follows the background,
 * so one field is enough — YAGNI on a separate tone dropdown until needed.
 */
export const backgroundField: TinaField = {
  type: 'string',
  label: 'Bakgrund',
  name: 'background',
  options: [
    { label: 'Ljus (sand, standard)', value: 'light' },
    { label: 'Mörkblå (EFS-blå)', value: 'navy' }
  ],
  // Tina does not support field-level defaultValue; the per-block
  // ui.defaultItem entries set background: 'light' instead.
  description: 'Välj sektionens bakgrund. Textfärgen anpassas automatiskt.'
};

export type BlockBackground = 'light' | 'navy' | undefined;
