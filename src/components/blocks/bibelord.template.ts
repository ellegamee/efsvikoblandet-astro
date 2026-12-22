import type { Template } from 'tinacms';
import { backgroundField } from './shared-style.fields';

export const bibelordBlockSchema: Template = {
	name: 'bibelord',
	label: 'Dagens bibelord',
	fields: [
		{ ...backgroundField },
		{
			type: 'string',
			label: 'Rubrik',
			name: 'heading',
			defaultValue: 'Dagens bibelord',
		},
	],
	ui: {
		defaultItem: {
			background: 'light',
			heading: 'Dagens bibelord',
		},
	},
};
