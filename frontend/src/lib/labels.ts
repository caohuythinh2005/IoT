import type { LockerStatus, ShipmentState } from "../api/types";

export type Tone = "neutral" | "ok" | "info" | "warn" | "bad";

export const lockerStatusLabel: Record<LockerStatus, { text: string; tone: Tone }> = {
  UNKNOWN: { text: "Chưa có dữ liệu", tone: "neutral" },
  EMPTY: { text: "Trống", tone: "ok" },
  DEPOSITING: { text: "Đang nhận hàng", tone: "info" },
  OCCUPIED: { text: "Có hàng", tone: "info" },
  PICKING_UP: { text: "Đang lấy hàng", tone: "warn" },
  EXPIRED: { text: "Hết hạn – cần xử lý", tone: "bad" },
  ADMIN_OPEN: { text: "Admin đang mở", tone: "warn" },
  FAULT: { text: "Lỗi", tone: "bad" },
};

export const shipmentStateLabel: Record<ShipmentState, { text: string; hint: string; tone: Tone }> = {
  pending: { text: "Chờ bỏ hàng", hint: "Mở cửa ngăn, đặt kiện hàng vào và đóng cửa lại.", tone: "info" },
  ready: { text: "Sẵn sàng lấy", hint: "Mã lấy hàng đã gửi tới email người nhận.", tone: "ok" },
  reserved: { text: "Đang xác thực", hint: "Người nhận vừa nhập mã trên bàn phím.", tone: "warn" },
  opening: { text: "Đang mở cửa", hint: "Thiết bị đang mở khóa ngăn.", tone: "warn" },
  completed: { text: "Hoàn tất", hint: "", tone: "neutral" },
  cancelled: { text: "Đã hủy", hint: "", tone: "neutral" },
  fault: { text: "Lỗi – cần đối soát", hint: "Liên hệ quản trị viên; hệ thống không tự cấp lại mã.", tone: "bad" },
};

/** Device-reported command outcomes; `unknown_or_pending` means no result yet. */
export const commandResultLabel: Record<string, { text: string; tone: Tone }> = {
  unknown_or_pending: { text: "Đang chờ thiết bị", tone: "info" },
  accepted: { text: "Thiết bị đã nhận lệnh", tone: "ok" },
  rejected: { text: "Thiết bị từ chối", tone: "bad" },
  stale_or_clock_unset: { text: "Lệnh quá hạn hoặc thiết bị chưa đồng bộ giờ", tone: "bad" },
  authorization_required: { text: "Cần xác thực", tone: "bad" },
  device_error: { text: "Lỗi thiết bị", tone: "bad" },
  storage_error: { text: "Lỗi lưu trữ trên thiết bị", tone: "bad" },
};

/** Device timestamps are epoch seconds; 0/null means "never". */
export function formatEpoch(seconds: number | null | undefined): string {
  return seconds ? new Date(seconds * 1000).toLocaleString("vi-VN") : "—";
}

/** SQLite returns naive UTC datetimes ("2026-11-10T12:00:00"); force UTC parsing. */
export function parseUtcIso(iso: string): Date {
  const hasZone = /[zZ]|[+-]\d\d:?\d\d$/.test(iso);
  return new Date(hasZone ? iso : `${iso}Z`);
}

export function formatUtcIso(iso: string | null | undefined): string {
  return iso ? parseUtcIso(iso).toLocaleString("vi-VN") : "—";
}
