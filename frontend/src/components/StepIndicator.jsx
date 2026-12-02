import Icon from "./Icon";

// Numbered progress bar for multi-step forms. steps = ["Plan", "Details", ...], current = index
export default function StepIndicator({ steps, current }) {
  return (
    <ol className="steps">
      {steps.map((label, i) => {
        const state = i < current ? "done" : i === current ? "current" : "todo";
        return (
          <li key={label} className={`step ${state}`}>
            <span className="step-num">{state === "done" ? <Icon name="tick" size={14} strokeWidth={3} /> : i + 1}</span>
            <span className="step-label">{label}</span>
          </li>
        );
      })}
    </ol>
  );
}
