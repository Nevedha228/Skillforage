import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import Icon from "./Icon";
import { ALL_NAV } from "./navItems";

function useOutside(ref, onOut) {
  useEffect(() => {
    const h = (e) => { if (ref.current && !ref.current.contains(e.target)) onOut(); };
    document.addEventListener("mousedown", h);
    return () => document.removeEventListener("mousedown", h);
  }, [ref, onOut]);
}

export function Navbar({ onToggleMobile }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [q, setQ] = useState("");
  const [searchOpen, setSearchOpen] = useState(false);
  const [bellOpen, setBellOpen] = useState(false);
  const [userOpen, setUserOpen] = useState(false);
  const searchRef = useRef(null);
  const bellRef = useRef(null);
  const userRef = useRef(null);
  useOutside(searchRef, () => setSearchOpen(false));
  useOutside(bellRef, () => setBellOpen(false));
  useOutside(userRef, () => setUserOpen(false));

  // Quick-jump: typing filters the app's pages.
  const matches = useMemo(() => {
    const term = q.trim().toLowerCase();
    if (!term) return [];
    return ALL_NAV.filter((i) => i.label.toLowerCase().includes(term)).slice(0, 6);
  }, [q]);

  function go(path) {
    setQ(""); setSearchOpen(false); navigate(path);
  }

  const name = user?.username || "Student";
  const initial = name.charAt(0).toUpperCase();

  return (
    <header className="top-navbar">
      <div style={{ display: "flex", alignItems: "center", gap: 12, flex: 1, minWidth: 0 }}>
        <button type="button" className="icon-btn mobile-toggle" onClick={onToggleMobile} aria-label="Toggle navigation">
          <Icon name="menu" size={20} />
        </button>
        <div className="nav-search" ref={searchRef}>
          <Icon name="search" size={18} />
          <input
            type="search" placeholder="Search anything..." value={q} aria-label="Search pages"
            onChange={(e) => { setQ(e.target.value); setSearchOpen(true); }}
            onFocus={() => setSearchOpen(true)}
            onKeyDown={(e) => { if (e.key === "Enter" && matches[0]) go(matches[0].path); if (e.key === "Escape") setSearchOpen(false); }}
          />
          {searchOpen && q.trim() && (
            <div className="popover" style={{ left: 0, right: 0 }} role="listbox">
              {matches.length === 0 && <div className="pop-empty">No page matches “{q}”.</div>}
              {matches.map((m, i) => (
                <button key={m.path} type="button" className={`pop-item${i === 0 ? " is-first" : ""}`} onClick={() => go(m.path)}>
                  <Icon name={m.icon} size={16} /> {m.label}
                </button>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="nav-actions">
        <div ref={bellRef} style={{ position: "relative" }}>
          <button type="button" className="icon-btn" aria-label="Notifications" onClick={() => setBellOpen((v) => !v)}>
            <Icon name="bell" size={18} />
          </button>
          {bellOpen && (
            <div className="popover" style={{ right: 0 }}>
              <div className="pop-empty">You're all caught up. New updates will show here.</div>
            </div>
          )}
        </div>
        <div ref={userRef} style={{ position: "relative" }}>
          <button type="button" className="user-chip" onClick={() => setUserOpen((v) => !v)} aria-haspopup="menu" aria-expanded={userOpen}>
            <span className="avatar">{initial}</span>
            <span className="user-name">{name}</span>
            <Icon name="chevron" size={16} className="hide-sm" />
          </button>
          {userOpen && (
            <div className="popover" style={{ right: 0 }} role="menu">
              <div className="pop-empty" style={{ borderBottom: "1px solid var(--neutral-100)", marginBottom: 4 }}>
                <strong style={{ color: "var(--neutral-900)" }}>{name}</strong><br />
                Year {user?.year || 1} · {user?.degree || "B.Tech"}
                {user?.target_role && <><br />Target: {String(user.target_role).toUpperCase()}</>}
              </div>
              <Link to="/settings" onClick={() => setUserOpen(false)}><Icon name="user" size={16} /> Profile settings</Link>
              <button type="button" className="pop-item" onClick={logout}><Icon name="logout" size={16} /> Sign out</button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}

export default Navbar;
