import type { Template } from 'tinacms';
import { backgroundField } from '../shared-style.fields';

export const linkcardBlockSchema: Template = {
  name: 'linkcard',
  label: 'Bildlänk-kort',
  fields: [
    { ...backgroundField },
    { type: 'string', label: 'Rubrik', name: 'heading' },
    {
      type: 'object',
      list: true,
      name: 'items',
      label: 'Kort',
      ui: {
        // biome-ignore lint/suspicious/noExplicitAny: Tina itemProps receives an untyped CMS item
        itemProps: (item: Record<string, any> | null) => ({ label: item?.title ?? '' })
      },
      fields: [
        { type: 'image', label: 'Bild', name: 'image' },
        { type: 'string', label: 'Alt-text', name: 'alt' },
        { type: 'string', label: 'Rubrik på kortet', name: 'title' },
        { type: 'string', label: 'Länk', name: 'link' }
      ]
    }
  ],
  ui: {
    defaultItem: {
      background: 'light',
      heading: ''
    }
  }
};
