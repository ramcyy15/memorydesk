import type { Message } from "@/lib/api";

type Props = {
  messages: Message[];
};

export function SourcesPanel({ messages }: Props) {
  const lastWithSources = [...messages]
    .reverse()
    .find(
      (message) =>
        message.role === "agent" &&
        message.sources &&
        message.sources.length > 0,
    );
  const sources = lastWithSources?.sources ?? [];

  return (
    <aside className="card sidebar sidebar--right" aria-label="Sources">
      <section aria-labelledby="sources-heading">
        <div className="section-head">
          <h2 id="sources-heading" className="section-title">
            Sources
          </h2>
          <span className="section-meta">
            {sources.length > 0 ? `${sources.length} cited` : "None yet"}
          </span>
        </div>

        {sources.length === 0 ? (
          <p className="side-empty">
            Doc sections cited in the latest answer appear here.
          </p>
        ) : (
          <ol className="source-list">
            {sources.map((source) => (
              <li
                key={`${source.source}-${source.chunk_number}`}
                className="source-item"
              >
                <p className="source-heading">
                  {source.heading || source.source}
                </p>
                <p className="source-file">
                  {source.heading ? source.source : `Section ${source.chunk_number}`}
                </p>
              </li>
            ))}
          </ol>
        )}

        <p className="side-note">
          Replies use only the cited docs and saved memory.
        </p>
      </section>
    </aside>
  );
}
