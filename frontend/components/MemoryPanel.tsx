import type { Customer, Memory } from "@/lib/api";
import { displayName, formatDate, prettyKey } from "@/lib/format";

type Props = {
  customer: Customer;
  memories: Memory[];
};

export function MemoryPanel({ customer, memories }: Props) {
  return (
    <aside className="card sidebar sidebar--left" aria-label="Customer and memory">
      <section className="customer-block">
        <h2 className="customer-name">
          {displayName(customer.name, customer.email)}
        </h2>
        <p className="customer-email">{customer.email}</p>
      </section>

      <section aria-labelledby="memory-heading">
        <div className="section-head">
          <h2 id="memory-heading" className="section-title">
            Memory
          </h2>
          <span className="section-meta">{memories.length} saved</span>
        </div>

        {memories.length === 0 ? (
          <p className="side-empty">
            Nothing saved yet. Mention a plan, company, team size, or reply
            preference.
          </p>
        ) : (
          <ul className="memory-list">
            {memories.map((memory) => (
              <li key={memory.id} className="memory-item">
                <p className="memory-key">{prettyKey(memory.key)}</p>
                <p className="memory-value">{memory.value}</p>
                <p className="memory-statement">{memory.statement}</p>
                {memory.evidence_quote ? (
                  <p className="memory-quote">“{memory.evidence_quote}”</p>
                ) : null}
                <p className="memory-id">
                  Memory {memory.id}
                  {memory.last_confirmed_at
                    ? ` · confirmed ${formatDate(memory.last_confirmed_at)}`
                    : ""}
                </p>
              </li>
            ))}
          </ul>
        )}
      </section>
    </aside>
  );
}
