// Large dark banner with the courthouse illustration, used at the top of dashboards
export default function HeroBanner({ eyebrow, title, subtitle, children }) {
  return (
    <section className="hero">
      <div className="hero-text">
        {eyebrow && <span className="eyebrow">{eyebrow}</span>}
        <h1>{title}</h1>
        {subtitle && <p>{subtitle}</p>}
        {children && <div className="hero-actions">{children}</div>}
      </div>
    </section>
  );
}
