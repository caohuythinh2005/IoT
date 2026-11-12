import { Navigate, Route, Routes } from "react-router-dom";
import { RequireRole } from "./auth/RequireRole";
import { Layout } from "./components/Layout";
import { AdminDevicePage } from "./pages/AdminDevicePage";
import { AdminLogsPage } from "./pages/AdminLogsPage";
import { DepositPage } from "./pages/DepositPage";
import { LockersPage } from "./pages/LockersPage";
import { LoginPage } from "./pages/LoginPage";
import { ShipmentsPage } from "./pages/ShipmentsPage";

export function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />

      {/* Any signed-in user */}
      <Route element={<RequireRole />}>
        <Route element={<Layout />}>
          <Route index element={<LockersPage />} />

          {/* Shipper or admin (the backend rejects other roles with 403) */}
          <Route element={<RequireRole roles={["shipper", "admin"]} />}>
            <Route path="deposit" element={<DepositPage />} />
            <Route path="shipments" element={<ShipmentsPage />} />
          </Route>

          <Route element={<RequireRole roles={["admin"]} />}>
            <Route path="admin/device" element={<AdminDevicePage />} />
            <Route path="admin/logs" element={<AdminLogsPage />} />
          </Route>
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
