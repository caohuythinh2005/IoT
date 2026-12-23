import { Navigate, Route, Routes } from "react-router-dom";
import { RequireRole } from "./auth/RequireRole";
import { AppShell } from "./components/AppShell";
import { AdminLogsPage } from "./pages/AdminLogsPage";
import { StatsPage } from "./pages/StatsPage";
import { CabinetSetupPage } from "./pages/CabinetSetupPage";
import { ConnectionPage } from "./pages/ConnectionPage";
import { DepositPage } from "./pages/DepositPage";
import { LoginPage } from "./pages/LoginPage";
import { OverviewPage } from "./pages/OverviewPage";
import { ShipmentsPage } from "./pages/ShipmentsPage";

export function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />

      {/* Any signed-in user */}
      <Route element={<RequireRole />}>
        <Route element={<AppShell />}>
          <Route index element={<OverviewPage />} />

          {/* Shipper or admin (the backend rejects other roles with 403) */}
          <Route element={<RequireRole roles={["shipper", "admin"]} />}>
            <Route path="deposit" element={<DepositPage />} />
            <Route path="shipments" element={<ShipmentsPage />} />
          </Route>

          <Route element={<RequireRole roles={["admin"]} />}>
            <Route path="admin/cabinet" element={<CabinetSetupPage />} />
            <Route path="admin/connection" element={<ConnectionPage />} />
            <Route path="admin/device" element={<Navigate to="/admin/connection" replace />} />
            <Route path="admin/stats" element={<StatsPage />} />
            <Route path="admin/logs" element={<AdminLogsPage />} />
          </Route>
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
