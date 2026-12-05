import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import {
  Activity, BookOpen, Bot, ChevronDown, CircleHelp, Command, GitBranch,
  LayoutDashboard, Moon, PanelLeftClose, PanelLeftOpen, Search, Settings2,
  ShieldCheck, Sparkles, Sun, X,
} from "lucide-react";
import { cn } from "../lib/utils";

const navigation = [
  { label: "Overview", to: "/", icon: LayoutDashboard, end: true },
  { label: "AI Assistant", to: "/assistant", icon: Bot },
  { label: "Documents", to: "/documents", icon: BookOpen },
  { label: "Knowledge Graph", to: "/knowledge-graph", icon: GitBranch },
  { label: "Agent Activity", to: "/activity", icon: Activity },
  { label: "Evaluation", to: "/evaluation", icon: ShieldCheck },
  { label: "Settings", to: "/settings", icon: Settings2 },
];

type Theme = "light" | "dark";

export function AppShell() {
  const location = useLocation();
  const reduceMotion = useReducedMotion();
  const [theme, setTheme] = useState<Theme>(() => {
    const savedTheme = window.localStorage.getItem("serendib-assist-theme");
    return savedTheme === "dark" ? "dark" : "light";
  });
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [helpOpen, setHelpOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    document.documentElement.style.colorScheme = theme;
    window.localStorage.setItem("serendib-assist-theme", theme);
  }, [theme]);

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setSearchOpen((open) => !open);
        setSearchQuery("");
      }
      if (event.key === "Escape") {
        setSearchOpen(false);
        setHelpOpen(false);
        setProfileOpen(false);
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);

  const toggleTheme = () => {
    setTheme((currentTheme) => currentTheme === "dark" ? "light" : "dark");
  };
  const pageTitle = navigation.find((item) => item.to === location.pathname)?.label ?? "Overview";
  const filteredNavigation = navigation.filter((item) =>
    item.label.toLowerCase().includes(searchQuery.trim().toLowerCase())
  );

  return (
    <div className={cn("app-shell", sidebarCollapsed && "sidebar-collapsed")}>
      <aside className="sidebar">
        <div className="brand-lockup">
          <div className="brand-mark"><span>S</span><i /></div>
          <div className="brand-copy"><div className="brand-name">serendib<span>assist</span></div><div className="brand-caption">BANKING INTELLIGENCE</div></div>
          <button
            className="icon-button sidebar-collapse"
            type="button"
            onClick={() => setSidebarCollapsed((collapsed) => !collapsed)}
            aria-label={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
            aria-expanded={!sidebarCollapsed}
            title={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {sidebarCollapsed ? <PanelLeftOpen size={17} /> : <PanelLeftClose size={17} />}
          </button>
        </div>
        <div className="workspace-switcher">
          <div className="workspace-avatar">SB</div>
          <div className="workspace-copy"><strong>Serendib Bank</strong><span>Project workspace</span></div>
        </div>
        <div className="nav-label">WORKSPACE</div>
        <nav className="main-nav" aria-label="Main navigation">
          {navigation.filter((item) => item.to !== "/settings").map(({ label, to, icon: Icon, end }) => (
            <NavLink key={to} to={to} end={end} title={sidebarCollapsed ? label : undefined} className={({ isActive }) => cn("nav-link", isActive && "active")}>
              <Icon size={18} strokeWidth={1.8} /><span>{label}</span>
              {label === "AI Assistant" && <span className="nav-live-dot" />}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="sidebar-help"><div className="help-icon"><CircleHelp size={17} /></div><div><strong>Need a hand?</strong><span>Read the project guide</span></div></div>
          <NavLink to="/settings" title={sidebarCollapsed ? "Settings" : undefined} className={({ isActive }) => cn("nav-link settings-link", isActive && "active")}><Settings2 size={18} /><span>Settings</span></NavLink>
          <div className="profile-row">
            <div className="profile-avatar">PA</div>
            <div className="profile-copy"><strong>Project Admin</strong><span>Group A · NIBM</span></div>
            <button className="icon-button profile-menu-trigger" type="button" onClick={() => setProfileOpen((open) => !open)} aria-label="Profile information" aria-expanded={profileOpen}><ChevronDown size={16} /></button>
            {profileOpen && <div className="profile-popover"><strong>Project Admin</strong><span>Group A · NIBM</span><small>Local development preview</small><button type="button" onClick={() => setProfileOpen(false)}>Close</button></div>}
          </div>
        </div>
      </aside>
      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumb"><span>Workspace</span><span className="crumb-slash">/</span><strong>{pageTitle}</strong></div>
          <div className="topbar-actions">
            <button className="search-shortcut" type="button" onClick={() => { setSearchOpen(true); setSearchQuery(""); }} aria-label="Open page search">
              <Search size={15} /><span>Search pages</span><kbd><Command size={11} /> K</kbd>
            </button>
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
            <div className="help-menu-wrap">
              <button className="icon-button top-help" type="button" aria-label="Open help" aria-expanded={helpOpen} onClick={() => setHelpOpen((open) => !open)}><CircleHelp size={18} /></button>
              {helpOpen && <div className="help-popover"><strong>Serendib Assist help</strong><p>Use the sidebar to move between the workspace pages. The assistant, document ingestion and agent services are still being integrated.</p><NavLink to="/assistant" onClick={() => setHelpOpen(false)}>Open AI Assistant</NavLink><NavLink to="/activity" onClick={() => setHelpOpen(false)}>View Agent Activity</NavLink></div>}
            </div>
            <div className="top-avatar" title="Project Admin">PA</div>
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
      {searchOpen && (
        <div className="command-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) setSearchOpen(false); }}>
          <section className="command-dialog" role="dialog" aria-modal="true" aria-label="Search workspace pages">
            <div className="command-search"><Search size={18} /><input autoFocus value={searchQuery} onChange={(event) => setSearchQuery(event.target.value)} placeholder="Search workspace pages..." /><button type="button" className="icon-button" onClick={() => setSearchOpen(false)} aria-label="Close search"><X size={17} /></button></div>
            <div className="command-results">
              <span className="command-label">NAVIGATION</span>
              {filteredNavigation.length ? filteredNavigation.map(({ label, to, icon: Icon }) => (
                <NavLink key={to} to={to} className="command-result" onClick={() => setSearchOpen(false)}><Icon size={17} /><span>{label}</span><span className="command-open">Open</span></NavLink>
              )) : <p className="command-empty">No matching pages found.</p>}
            </div>
            <div className="command-hint">Press <kbd>Esc</kbd> to close</div>
          </section>
        </div>
      )}
    </div>
  );
}
