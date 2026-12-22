import type { Field } from 'tinacms';

/**
 * Shared "styling" fields injected into every block template so the editor can
 * pick a background per section. Tone (text colour) follows the background,
 * so one field is enough — YAGNI on a separate tone dropdown until needed.
 */
export const backgroundField: Field = {
	type: 'string',
	label: 'Bakgrund',
	name: 'background',
	options: [
		{ label: 'Ljus (sand, standard)', value: 'light' },
		{ label: 'Mörkblå (EFS-blå)', value: 'navy' },
	],
	defaultValue: 'light',
	description: 'Välj sektionens bakgrund. Textfärgen anpassas automatiskt.',
};

export type BlockBackground = 'light' | 'navy' | undefined;
