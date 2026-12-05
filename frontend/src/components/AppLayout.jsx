import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import { Sidebar } from "./Sidebar";
import { Navbar } from "./Navbar";
import Icon from "./Icon";
import { BOTTOM_NAV } from "./navItems";
import CareerJourneyBar from "./CareerJourneyBar";

// The dashboard is fully dark, like the design; other pages sit on a light panel inside the dark shell.
const DARK_ROUTES = ["/dashboard"];

export function AppLayout() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const { pathname } = useLocation();
  const dark = DARK_ROUTES.includes(pathname);

  useEffect(() => { setMobileOpen(false); window.scrollTo(0, 0); }, [pathname]);

  return (
    <div className="app-layout">
      <Sidebar mobileOpen={mobileOpen} onClose={() => setMobileOpen(false)} />
      <div className={`scrim${mobileOpen ? " show" : ""}`} onClick={() => setMobileOpen(false)} />
      <div className="main-wrapper">
        <div className={`main-panel${dark ? " theme-dark" : ""}`}>
          <Navbar onToggleMobile={() => setMobileOpen((o) => !o)} />
          <CareerJourneyBar />
          <main className="page-content"><Outlet /></main>
        </div>
      </div>
      <nav className="bottom-nav" aria-label="Quick navigation">
        {BOTTOM_NAV.map((i) => (
          <NavLink key={i.path} to={i.path} className={({ isActive }) => (isActive ? "active" : "")}>
            <Icon name={i.icon} size={20} />{i.label}
          </NavLink>
        ))}
      </nav>
    </div>
  );
}

export default AppLayout;
