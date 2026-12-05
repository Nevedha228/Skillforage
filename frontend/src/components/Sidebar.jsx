import { NavLink } from "react-router-dom";
import Icon from "./Icon";
import Logo from "./Logo";
import { PRIMARY_NAV, MORE_NAV } from "./navItems";

export function Sidebar({ mobileOpen, onClose }) {
  const link = (item, minor) => (
    <NavLink
      key={item.path}
      to={item.path}
      onClick={onClose}
      className={({ isActive }) => `nav-item${isActive ? " active" : ""}${minor ? " is-minor" : ""}`}
    >
      <Icon name={item.icon} size={minor ? 16 : 18} />
      <span>{item.label}</span>
    </NavLink>
  );

  return (
    <aside className={`sidebar-container${mobileOpen ? " mobile-open" : ""}`} aria-label="Main navigation">
      <div className="sidebar-header"><Logo to="/dashboard" size={38} /></div>
      <nav className="sidebar-nav">
        {PRIMARY_NAV.map((i) => link(i))}
        <div className="nav-divider" />
        <div className="nav-section-title">More tools</div>
        {MORE_NAV.map((i) => link(i, true))}
        <div className="nav-divider" />
        {link({ label: "Profile", path: "/settings", icon: "user" }, true)}
      </nav>
    </aside>
  );
}

export default Sidebar;
