import { useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import Icon from "../components/Icon";
import useTheme from "../hooks/useTheme";
import NotificationBell from "./NotificationBell";
import UserMenu from "./UserMenu";

// Shared page shell: sidebar navigation + top bar (bell, theme, user menu) + main content.
// ClientLayout and AdminLayout pass in different menu links.
export default function AppLayout({ links, areaLabel }) {
  const { theme, toggleTheme } = useTheme();
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <div className="shell">
      <aside className={`sidebar ${menuOpen ? "open" : ""}`}>
        <div className="brand">
          <span className="brand-mark">
            <Icon name="scales" size={22} />
          </span>
          <div>
            <strong>SecureLife</strong>
            <span>{areaLabel} portal</span>
          </div>
        </div>
        <nav>
          {links.map((link) => (
            <NavLink key={link.to} to={link.to} end={link.end} onClick={() => setMenuOpen(false)}>
              <Icon name={link.icon} size={18} />
              {link.label}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-foot small">
          <Icon name="lock" size={14} /> Secured with JWT
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <button type="button" className="icon-btn menu-btn" onClick={() => setMenuOpen(!menuOpen)} aria-label="Menu">
            <Icon name="list" size={20} />
          </button>
          <div className="topbar-right">
            <button
              type="button"
              className="icon-btn"
              onClick={toggleTheme}
              aria-label={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
              title={theme === "dark" ? "Light mode" : "Dark mode"}
            >
              <Icon name={theme === "dark" ? "sun" : "moon"} size={19} />
            </button>
            <NotificationBell />
            <UserMenu />
          </div>
        </header>
        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
