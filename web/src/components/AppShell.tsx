import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { useCabinet, useLockers } from "../hooks/queries";
import { LanguageSwitch, useT, type MessageKey } from "../i18n";
import { CabinetFocusProvider, useCabinetFocus } from "./CabinetContext";
import { CabinetView } from "./CabinetView";
import { Icon, type IconName } from "./Icon";
import { PickupWatcher } from "./PickupWatcher";
import { isStale, SlotDetail } from "./SlotDetail";

interface NavItem { to: string; label: MessageKey; icon: IconName; admin?: boolean; end?: boolean }

const NAV: NavItem[] = [
  { to: "/", label: "nav.overview", icon: "grid", end: true },
  { to: "/deposit", label: "nav.deposit", icon: "package" },
  { to: "/shipments", label: "nav.shipments", icon: "list" },
  { to: "/admin/cabinet", label: "nav.cabinet", icon: "cabinet", admin: true },
  { to: "/admin/stats", label: "nav.stats", icon: "chart", admin: true },
  { to: "/admin/connection", label: "nav.connection", icon: "plug", admin: true },
  { to: "/admin/logs", label: "nav.logs", icon: "logs", admin: true },
];

/** The live cabinet drawn as it is built, on the left of every page. */
function CabinetPanel() {
  const t = useT();
  const cabinet = useCabinet();
  const lockers = useLockers();
  const { selected, select, marks } = useCabinetFocus();
  const slots = lockers.data ?? [];
  const live = slots.length > 0 && slots.some((s) => !isStale(s));
  const compartment = cabinet.data?.compartments.find((c) => c.slot_id === selected);

  return (
    <section className="cab-panel">
      <header>
        <div>
          <span className="eyebrow">{t("panel.connectedCabinet")}</span>
          <strong>{cabinet.data?.name ?? t("common.loading")}</strong>
        </div>
        <span className={`live-dot ${live ? "on" : "off"}`} title={t(live ? "panel.onlineHint" : "panel.offlineHint")}>
          {t(live ? "panel.online" : "panel.offline")}
        </span>
      </header>
      {cabinet.data && (
        <CabinetView compact layout={cabinet.data} lockers={slots} selected={selected} marks={marks}
          onSelect={(id) => select(selected === id ? null : id)} />
      )}
      {selected !== null ? (
        <SlotDetail slotId={selected} slot={slots.find((s) => s.slot_id === selected)} compartment={compartment}
          onClose={() => select(null)} />
      ) : (
        <ul className="legend">
          <li><i className="tone-ok" />{t("panel.legendEmpty")}</li>
          <li><i className="tone-info" />{t("panel.legendOccupied")}</li>
          <li><i className="tone-warn" />{t("panel.legendBusy")}</li>
          <li><i className="tone-bad" />{t("panel.legendFault")}</li>
        </ul>
      )}
    </section>
  );
}

export function AppShell() {
  const { user, logout, hasRole } = useAuth();
  const t = useT();
  return (
    <CabinetFocusProvider>
      <div className="app">
        <aside className="sidebar">
          <div className="brand">
            <span className="brand-mark"><Icon name="cabinet" size={20} /></span>
            <div><strong>{t("app.name")}</strong><span>{t("app.tagline")}</span></div>
          </div>
          <nav className="nav">
            {NAV.filter((n) => !n.admin || hasRole("admin")).map((n) => (
              <NavLink key={n.to} to={n.to} end={n.end}><Icon name={n.icon} />{t(n.label)}</NavLink>
            ))}
          </nav>
          <CabinetPanel />
          <footer className="user">
            <span className="avatar">{user?.username.slice(0, 1).toUpperCase()}</span>
            <div><strong>{user?.username}</strong><span>{user && t(`role.${user.role}`)}</span></div>
            <LanguageSwitch />
            <button className="icon-btn" onClick={logout} title={t("nav.logout")} aria-label={t("nav.logout")}>
              <Icon name="logout" />
            </button>
          </footer>
        </aside>
        <main className="content"><Outlet /></main>
        <PickupWatcher />
      </div>
    </CabinetFocusProvider>
  );
}
