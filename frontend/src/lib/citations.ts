const CITATION_MARKER = /\[(\d+)\](?!\()/g

/**
 * Turns citation markers like [1] into internal markdown links so ReactMarkdown
 * can render them as buttons without touching normal markdown links.
 */
export function linkCitationMarkers(markdown: string): string {
  return markdown.replace(CITATION_MARKER, '[$1](#citation-$1)')
}
