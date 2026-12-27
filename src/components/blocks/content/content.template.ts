import type { Template } from 'tinacms';
import { backgroundField } from '../shared-style.fields';

export const contentBlockSchema: Template = {
  name: 'content',
  label: 'Content',
  fields: [{ ...backgroundField }, { type: 'rich-text', label: 'Body', name: 'body' }],
  ui: {
    defaultItem: {
      body: 'Lorem ipsum dolor sit amet, consectetuer adipiscing elit. Donec odio.'
    }
  }
};
