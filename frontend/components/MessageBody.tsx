import type { ReactNode } from "react";

const CITATION_PATTERN = /(\[[^\[\]\n]{1,80}\])/g;

export function MessageBody({ content }: { content: string }) {
  const parts = content.split(CITATION_PATTERN);
  const nodes: ReactNode[] = parts.map((part, index) => {
    if (index % 2 === 1) {
      return (
        <span className="cite" key={index}>
          {part}
        </span>
      );
    }
    return <span key={index}>{part}</span>;
  });

  return <div className="msg-body">{nodes}</div>;
}
