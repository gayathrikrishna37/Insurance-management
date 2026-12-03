import { useEffect, useState } from "react";

// Counts the seconds while `running` is true (e.g. while waiting for the AI), so the user sees progress
export default function useElapsedSeconds(running) {
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    if (!running) return undefined;
    setSeconds(0);
    const timer = setInterval(() => setSeconds((s) => s + 1), 1000);
    return () => clearInterval(timer);
  }, [running]);
  return seconds;
}
