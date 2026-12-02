// Loading placeholder: grey "shimmer" shapes in the layout of a typical page,
// so the screen doesn't jump when the real data arrives.
export default function Loader({ variant = "page" }) {
  if (variant === "inline") {
    return (
      <div className="skeleton-stack" aria-busy="true" aria-label="Loading">
        <div className="skeleton skeleton-line" />
        <div className="skeleton skeleton-line short" />
      </div>
    );
  }
  return (
    <div className="skeleton-page" aria-busy="true" aria-label="Loading">
      <div className="skeleton skeleton-title" />
      <div className="skeleton skeleton-line short" />
      <div className="skeleton-grid">
        {[1, 2, 3, 4].map((n) => (
          <div key={n} className="skeleton skeleton-card" />
        ))}
      </div>
      <div className="skeleton skeleton-block" />
    </div>
  );
}
