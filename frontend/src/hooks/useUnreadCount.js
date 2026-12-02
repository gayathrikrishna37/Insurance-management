import { useCallback, useEffect, useState } from "react";
import { getUnreadCount } from "../services/notificationService";

const POLL_MS = 15000;

// Asks the server for the unread notification count every 15 seconds,
// so the bell updates without reloading the page ("live" notifications).
export default function useUnreadCount() {
  const [count, setCount] = useState(0);

  const refresh = useCallback(async () => {
    try {
      setCount(await getUnreadCount());
    } catch {
      // ignore temporary network errors; the next poll will retry
    }
  }, []);

  useEffect(() => {
    refresh();
    const timer = setInterval(refresh, POLL_MS);
    return () => clearInterval(timer);
  }, [refresh]);

  return { count, refresh };
}
