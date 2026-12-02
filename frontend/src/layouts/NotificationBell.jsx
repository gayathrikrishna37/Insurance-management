import { useEffect, useRef, useState } from "react";
import Icon from "../components/Icon";
import useUnreadCount from "../hooks/useUnreadCount";
import { getMyNotifications, markAllRead, markRead } from "../services/notificationService";
import { formatDateTime } from "../utils/format";

// Bell icon in the top bar: shows the unread count (refreshed every 15 s) and a drop-down list.
export default function NotificationBell() {
  const { count, refresh } = useUnreadCount();
  const [open, setOpen] = useState(false);
  const [items, setItems] = useState([]);
  const wrapper = useRef(null);

  // Close the drop-down when clicking anywhere else on the page
  useEffect(() => {
    const close = (e) => wrapper.current && !wrapper.current.contains(e.target) && setOpen(false);
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, []);

  const toggle = async () => {
    const next = !open;
    setOpen(next);
    if (next) {
      try {
        setItems((await getMyNotifications()).slice(0, 8));
      } catch {
        setItems([]);
      }
    }
  };

  const readOne = async (note) => {
    if (note.is_read) return;
    await markRead(note.id);
    setItems((list) => list.map((n) => (n.id === note.id ? { ...n, is_read: true } : n)));
    refresh();
  };

  const readAll = async () => {
    await markAllRead();
    setItems((list) => list.map((n) => ({ ...n, is_read: true })));
    refresh();
  };

  return (
    <div className="bell" ref={wrapper}>
      <button type="button" className="icon-btn" onClick={toggle} aria-label={`Notifications (${count} unread)`}>
        <Icon name="bell" size={19} />
        {count > 0 && <span className="bell-count">{count > 9 ? "9+" : count}</span>}
      </button>
      {open && (
        <div className="dropdown bell-menu">
          <div className="dropdown-head">
            <strong>Notifications</strong>
            {count > 0 && (
              <button type="button" className="text-link" onClick={readAll}>Mark all read</button>
            )}
          </div>
          {items.length === 0 ? (
            <div className="empty small">You're all caught up.</div>
          ) : (
            <ul>
              {items.map((n) => (
                <li key={n.id}>
                  <button type="button" className={`note-item ${n.is_read ? "" : "unread"}`} onClick={() => readOne(n)}>
                    <strong>{n.title}</strong>
                    <span>{n.message}</span>
                    <small className="muted">{formatDateTime(n.created_at)}</small>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
