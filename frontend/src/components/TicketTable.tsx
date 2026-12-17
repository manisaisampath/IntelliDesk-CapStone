import type { Ticket } from "../types/api";
import { formatDate, pretty } from "../utils/format";
export function TicketTable({
  tickets,
  onOpen,
}: {
  tickets: Ticket[];
  onOpen(ticket: Ticket): void;
}) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Ticket</th>
            <th>Subject</th>
            <th>Status</th>
            <th>Priority</th>
            <th>Updated</th>
          </tr>
        </thead>
        <tbody>
          {tickets.map((ticket) => (
            <tr
              key={ticket.id}
              onClick={() => onOpen(ticket)}
              tabIndex={0}
              onKeyDown={(event) => {
                if (event.key === "Enter") onOpen(ticket);
              }}
            >
              <td className="ticket-num">#{ticket.ticket_number}</td>
              <td>
                <strong>{ticket.subject}</strong>
                <small>{ticket.category || "Uncategorized"}</small>
              </td>
              <td>
                <span className={`badge status-${ticket.status}`}>{pretty(ticket.status)}</span>
              </td>
              <td>
                <span className={`priority priority-${ticket.priority}`}>
                  <i />
                  {pretty(ticket.priority)}
                </span>
              </td>
              <td>{formatDate(ticket.updated_at)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
