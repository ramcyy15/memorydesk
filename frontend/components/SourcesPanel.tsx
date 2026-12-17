import type { Message } from "@/lib/api";
import { DocumentIcon, SearchIcon } from "./icons";

type Props = {
  messages: Message[];
};

const KNOWLEDGE_BASE = [
  { title: "Refund policy", file: "refund-policy.md" },
  { title: "Plans and pricing", file: "plans-and-pricing.md" },
  { title: "Account and billing", file: "account-and-billing.md" },
  { title: "Troubleshooting", file: "troubleshooting.md" },
];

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
          <div className="sources-empty">
            <span className="sources-empty-icon">
              <SearchIcon width={22} height={22} />
            </span>
            <p className="sources-empty-title">No sources cited yet</p>
            <p className="sources-empty-text">
              Help-doc sections used in the latest answer appear here.
            </p>
          </div>
        ) : (
          <ol className="source-list">
            {sources.map((source) => (
              <li
                key={`${source.source}-${source.chunk_number}`}
                className="source-item"
              >
                <span className="source-icon">
                  <DocumentIcon width={15} height={15} />
                </span>
                <span className="source-copy">
                  <span className="source-heading">
                    {source.heading || source.source}
                  </span>
                  <span className="source-file">
                    {source.heading
                      ? source.source
                      : `Section ${source.chunk_number}`}
                  </span>
                </span>
              </li>
            ))}
          </ol>
        )}

        <div className="kb-block">
          <p className="kb-label">In the knowledge base</p>
          <ul className="kb-list">
            {KNOWLEDGE_BASE.map((doc) => (
              <li key={doc.file} className="kb-item">
                <span className="kb-icon">
                  <DocumentIcon width={15} height={15} />
                </span>
                <span className="kb-copy">
                  <span className="kb-title">{doc.title}</span>
                  <span className="kb-file">{doc.file}</span>
                </span>
              </li>
            ))}
          </ul>
        </div>

        <p className="side-note">
          Replies use only the cited docs and saved memory.
        </p>
      </section>
    </aside>
  );
}
