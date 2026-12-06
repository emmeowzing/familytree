import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import rehypeSlug from 'rehype-slug';
import type { WebArchive } from './archive.generated';
import { resolveLink } from './model';

/** Render source Markdown without raw HTML, scripts or automatic external image requests. */
export function Markdown({ text, from, archive }: { text: string; from: string; archive: WebArchive }) {
  return <ReactMarkdown remarkPlugins={[remarkGfm]} rehypePlugins={[rehypeSlug]} urlTransform={(url) => resolveLink(url, from, archive) ?? ''}
    components={{
      a: ({ href, children }) => href ? <a href={href} target={href.startsWith('#') ? undefined : '_blank'} rel="noopener noreferrer">{children}</a> : <span>{children}</span>,
      img: ({ src, alt }) => typeof src === 'string' && src ? <a href={src} target="_blank" rel="noopener noreferrer">{alt || 'Open source image'}</a> : <span>{alt}</span>,
    }}>{text}</ReactMarkdown>;
}
