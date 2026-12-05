import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import {
  Activity, BookOpen, Bot, ChevronDown, CircleHelp, Command, GitBranch,
  LayoutDashboard, Moon, PanelLeftClose, Search, Settings2, ShieldCheck,
  Sparkles, Sun,
} from "lucide-react";
import { cn } from "../lib/utils";

const navigation = [
  { label: "Overview", to: "/", icon: LayoutDashboard, end: true },
  { label: "AI Assistant", to: "/assistant", icon: Bot },
  { label: "Documents", to: "/documents", icon: BookOpen },
  { label: "Knowledge Graph", to: "/knowledge-graph", icon: GitBranch },
  { label: "Agent Activity", to: "/activity", icon: Activity },
  { label: "Evaluation", to: "/evaluation", icon: ShieldCheck },
];

type Theme = "light" | "dark";

export function AppShell() {
  const location = useLocation();
  const reduceMotion = useReducedMotion();
  const [theme, setTheme] = useState<Theme>(() => {
    const savedTheme = window.localStorage.getItem("serendib-assist-theme");
    return savedTheme === "dark" ? "dark" : "light";
  });

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    document.documentElement.style.colorScheme = theme;
    window.localStorage.setItem("serendib-assist-theme", theme);
  }, [theme]);

  const toggleTheme = () => {
    setTheme((currentTheme) => currentTheme === "dark" ? "light" : "dark");
  };

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand-lockup">
          <div className="brand-mark"><span>S</span><i /></div>
          <div><div className="brand-name">serendib<span>assist</span></div><div className="brand-caption">BANKING INTELLIGENCE</div></div>
          <button className="icon-button sidebar-collapse" aria-label="Collapse sidebar"><PanelLeftClose size={17} /></button>
        </div>
        <div className="workspace-switcher">
          <div className="workspace-avatar">SB</div>
          <div className="workspace-copy"><strong>Serendib Bank</strong><span>Project workspace</span></div>
          <ChevronDown size={15} className="muted-icon" />
        </div>
        <div className="nav-label">WORKSPACE</div>
        <nav className="main-nav" aria-label="Main navigation">
          {navigation.map(({ label, to, icon: Icon, end }) => (
            <NavLink key={to} to={to} end={end} className={({ isActive }) => cn("nav-link", isActive && "active")}>
              <Icon size={18} strokeWidth={1.8} /><span>{label}</span>
              {label === "AI Assistant" && <span className="nav-live-dot" />}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="sidebar-help"><div className="help-icon"><CircleHelp size={17} /></div><div><strong>Need a hand?</strong><span>Read the project guide</span></div></div>
          <NavLink to="/settings" className={({ isActive }) => cn("nav-link settings-link", isActive && "active")}><Settings2 size={18} /><span>Settings</span></NavLink>
          <div className="profile-row"><div className="profile-avatar">PA</div><div className="profile-copy"><strong>Project Admin</strong><span>Group A · NIBM</span></div><button className="icon-button" aria-label="Profile options"><ChevronDown size={16} /></button></div>
        </div>
      </aside>
      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumb"><span>Workspace</span><span className="crumb-slash">/</span><strong>Overview</strong></div>
          <div className="topbar-actions">
            <div className="search-shortcut"><Search size={15} /><span>Search anything</span><kbd><Command size={11} /> K</kbd></div>
            <button
              className="icon-button theme-toggle"
              type="button"
              onClick={toggleTheme}
              aria-label={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
              aria-pressed={theme === "dark"}
              title={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
            >
              <AnimatePresence mode="wait" initial={false}>
                <motion.span
                  key={theme}
                  initial={reduceMotion ? false : { opacity: 0, rotate: -35, scale: 0.7 }}
                  animate={{ opacity: 1, rotate: 0, scale: 1 }}
                  exit={reduceMotion ? undefined : { opacity: 0, rotate: 35, scale: 0.7 }}
                  transition={{ duration: reduceMotion ? 0 : 0.2 }}
                  className="theme-icon"
                >
                  {theme === "dark" ? <Sun size={18} /> : <Moon size={18} />}
                </motion.span>
              </AnimatePresence>
            </button>
            <button className="icon-button top-help" aria-label="Help"><CircleHelp size={18} /></button>
            <div className="top-avatar">PA</div>
          </div>
        </header>
        <div className="page-content">
          <AnimatePresence mode="wait" initial={false}>
            <motion.div
              key={location.pathname}
              className="route-transition"
              initial={reduceMotion ? false : { opacity: 0, y: 9 }}
              animate={{ opacity: 1, y: 0 }}
              exit={reduceMotion ? undefined : { opacity: 0, y: -5 }}
              transition={{ duration: reduceMotion ? 0 : 0.22, ease: "easeOut" }}
            >
              <Outlet />
            </motion.div>
          </AnimatePresence>
        </div>
        <footer className="app-footer"><span><Sparkles size={13} /> Serendib Assist <span className="footer-dot">·</span> Local development preview</span><span>Evidence first. Every answer accounted for.</span></footer>
      </main>
    </div>
  );
}
