import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";

export function Layout() {
  const { user, logout, hasRole } = useAuth();
  return (
    <div className="shell">
      <header className="topbar">
        <strong className="brand">Smart Locker</strong>
        <nav>
          <NavLink to="/" end>Tủ khóa</NavLink>
          <NavLink to="/deposit">Gửi hàng</NavLink>
          <NavLink to="/shipments">Đơn đang xử lý</NavLink>
          {hasRole("admin") && <NavLink to="/admin/device">Thiết bị</NavLink>}
          {hasRole("admin") && <NavLink to="/admin/logs">Nhật ký</NavLink>}
        </nav>
        <span className="spacer" />
        <span className="muted">{user?.username} ({user?.role})</span>
        <button className="ghost" onClick={logout}>Đăng xuất</button>
      </header>
      <main><Outlet /></main>
    </div>
  );
}
