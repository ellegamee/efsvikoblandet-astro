import type { Template } from 'tinacms';
import { backgroundField } from '../shared-style.fields';

export const upcomingBlockSchema: Template = {
  name: 'upcoming',
  label: 'Kommande program',
  fields: [
    { ...backgroundField },
    {
      type: 'string',
      label: 'Rubrik',
      name: 'heading',
      description: 'Valfri rubrik ovanför listan, t.ex. "Kommande program".'
    },
    {
      type: 'number',
      label: 'Antal events',
      name: 'count',
      description: 'Hur många kommande events som listas.'
    },
    {
      type: 'string',
      label: 'Eventmall',
      name: 'itemTemplate',
      description: 'HTML per event. Platshållare: [title] och [when].',
      ui: {
        component: 'textarea'
      }
    }
  ],
  ui: {
    defaultItem: {
      background: 'light',
      heading: '',
      count: 5,
      itemTemplate: '<h3>[title]</h3><p><strong>[when]</strong></p>'
    }
  }
};
