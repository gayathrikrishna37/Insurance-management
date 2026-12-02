import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import Icon from "../components/Icon";
import useAuth from "../hooks/useAuth";

export const initialsOf = (name) =>
  (name || "?")
    .split(" ")
    .map((part) => part[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();

// Avatar button in the top bar with a small menu (profile, home page, log out)
export default function UserMenu() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const wrapper = useRef(null);

  useEffect(() => {
    const close = (e) => wrapper.current && !wrapper.current.contains(e.target) && setOpen(false);
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, []);

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <div className="user-menu" ref={wrapper}>
      <button type="button" className="user-trigger" onClick={() => setOpen(!open)} aria-expanded={open}>
        <span className="avatar">{initialsOf(user?.full_name)}</span>
        <span className="user-trigger-text">
          <strong>{user?.full_name}</strong>
          <small>{user?.role}</small>
        </span>
        <Icon name="chevron" size={16} />
      </button>
      {open && (
        <div className="dropdown menu-list">
          {user?.role === "client" && (
            <Link to="/client/profile" onClick={() => setOpen(false)}>
              <Icon name="user" size={16} /> My profile
            </Link>
          )}
          <Link to="/" onClick={() => setOpen(false)}>
            <Icon name="home" size={16} /> Public home page
          </Link>
          <button type="button" onClick={handleLogout}>
            <Icon name="logout" size={16} /> Log out
          </button>
        </div>
      )}
    </div>
  );
}
