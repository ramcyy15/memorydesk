import type { Message as MessageType } from "@/lib/api";
import { formatTime } from "@/lib/format";
import { MessageBody } from "./MessageBody";

export function Message({
  message,
  pending = false,
}: {
  message: Pick<MessageType, "role" | "content" | "created_at"> & { id?: number };
  pending?: boolean;
}) {
  const isCustomer = message.role === "customer";
  return (
    <article
      className={`msg ${isCustomer ? "msg--customer" : "msg--agent"}${
        pending ? " msg--pending" : ""
      }`}
    >
      <div className="msg-block">
        <header className="msg-head">
          <span className="msg-role">
            {isCustomer ? "Customer" : "MemoryDesk"}
          </span>
          <span className="msg-meta">
            {pending ? "Sending…" : formatTime(message.created_at)}
          </span>
        </header>
        <div className="msg-bubble">
          <MessageBody content={message.content} />
        </div>
      </div>
    </article>
  );
}
