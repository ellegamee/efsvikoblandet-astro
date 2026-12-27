import type { Template } from 'tinacms';
import { backgroundField } from '../shared-style.fields';

export const calendarBlockSchema: Template = {
  name: 'calendar',
  label: 'Kalender',
  fields: [
    { ...backgroundField },
    {
      type: 'string',
      label: 'Rubrik',
      name: 'heading',
      description: 'Valfri rubrik ovanför kalendern, t.ex. "På gång".'
    }
  ],
  ui: {
    defaultItem: {
      background: 'light',
      heading: 'På gång'
    }
  }
};
