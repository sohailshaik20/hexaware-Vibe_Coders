import { useEffect, useState } from "react";
import { fmtDuration } from "../utils/format";

export default function Timer({ deadline, onExpire }) {
  const calc = () => (deadline ? Math.max(0, Math.floor((new Date(deadline) - Date.now()) / 1000)) : null);
  const [left, setLeft] = useState(calc);
  useEffect(() => {
    setLeft(calc());
    if (!deadline) return undefined;
    const t = setInterval(() => {
      const v = calc();
      setLeft(v);
      if (v === 0) { clearInterval(t); onExpire && onExpire(); }
    }, 1000);
    return () => clearInterval(t);
  }, [deadline]); // eslint-disable-line react-hooks/exhaustive-deps
  return <span className={`timer${left !== null && left < 300 ? " low" : ""}`} aria-label="Time remaining">{fmtDuration(left)}</span>;
}
