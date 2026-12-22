import type { Template } from 'tinacms';
import { backgroundField } from './shared-style.fields';

export const calendarBlockSchema: Template = {
	name: 'calendar',
	label: 'Kalender',
	fields: [
		{ ...backgroundField },
		{
			type: 'string',
			label: 'Rubrik',
			name: 'heading',
			description: 'Valfri rubrik ovanför kalendern, t.ex. "På gång".',
		},
		{
			type: 'string',
			label: 'Google Calendar iCal-länk',
			name: 'icalUrl',
			description: 'Den hemliga iCal-adressen från Google Kalender (Inställningar → Integrera kalender → Hemlig iCal-adress).',
		},
	],
	ui: {
		defaultItem: {
			background: 'light',
			heading: 'På gång',
			icalUrl: '',
		},
	},
};
