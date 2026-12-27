import type { Collection } from 'tinacms';
import { youTubeEmbedTemplate } from '../../src/components/mdx/youtubeEmbed/YouTubeEmbed.template';

export const BlogCollection: Collection = {
  name: 'blog',
  label: 'Blogs',
  path: 'src/content/blog',
  format: 'mdx',
  ui: {
    router({ document }) {
      return `/blog/${document._sys.filename}`;
    }
  },
  fields: [
    {
      type: 'string',
      name: 'title',
      label: 'Title',
      isTitle: true,
      required: true
    },
    {
      name: 'description',
      label: 'Description',
      type: 'string'
    },
    {
      name: 'pubDate',
      label: 'Publication Date',
      type: 'datetime'
    },
    {
      name: 'updatedDate',
      label: 'Updated Date',
      type: 'datetime'
    },
    {
      name: 'heroImage',
      label: 'Hero Image',
      type: 'image'
    },
    {
      type: 'string',
      name: 'pdf',
      label: 'PDF skärmversion',
      description: 'Sökväg till nyhetsbrevets PDF för skärm, t.ex. /wp-content/uploads/Nyhetsbrev-december-2024.pdf'
    },
    {
      type: 'string',
      name: 'pdfUtskrift',
      label: 'PDF utskriftversion',
      description: 'Sökväg till utskriftsvänlig PDF (kan lämnas tomt om det bara finns en version).'
    },
    {
      type: 'rich-text',
      name: 'body',
      label: 'Body',
      isBody: true,
      templates: [youTubeEmbedTemplate]
    }
  ]
};
