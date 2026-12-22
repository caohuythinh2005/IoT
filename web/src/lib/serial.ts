import { translate } from "../i18n";

/** Minimal Web Serial types (Chrome/Edge); the DOM library does not ship them yet. */
interface SerialPortLike {
  open(options: { baudRate: number }): Promise<void>;
  close(): Promise<void>;
  readable: ReadableStream<Uint8Array> | null;
  writable: WritableStream<Uint8Array> | null;
}

interface SerialLike {
  requestPort(): Promise<SerialPortLike>;
}

/** Fields accepted by the firmware provisioning command (src/platform/esp32/provisioning.c). */
export interface ProvisionConfig {
  device_id: string;
  ssid: string;
  password: string;
  mqtt_uri: string;
  mqtt_user: string;
  mqtt_password: string;
  demo_mode: boolean;
}

export type ProvisionResult = { ok: true; line: string } | { ok: false; line: string };

/** Firmware line buffer is 1100 bytes; provision.py keeps the payload under 1024. */
const MAX_PAYLOAD = 1024;
const BOOT_WAIT_MS = 2000;
const RESPONSE_TIMEOUT_MS = 10_000;

function serialApi(): SerialLike | null {
  return "serial" in navigator ? (navigator as Navigator & { serial: SerialLike }).serial : null;
}

export const serialSupported = (): boolean => serialApi() !== null;

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

/** Sends the provisioning line over USB, the same way firmware/tools/provision.py does, and
 *  waits for "PROVISION OK" or "PROVISION ERROR". Console output is passed to `onLine`;
 *  the configuration itself is never echoed. */
export async function provisionOverUsb(config: ProvisionConfig, onLine: (line: string) => void):
  Promise<ProvisionResult> {
  const serial = serialApi();
  if (!serial) throw new Error(translate("errors.serialUnsupported"));
  const payload = JSON.stringify({ type: "provision", config });
  const bytes = new TextEncoder().encode(payload + "\n");
  if (bytes.length > MAX_PAYLOAD) throw new Error(translate("errors.payloadTooLarge"));

  const port = await serial.requestPort();
  await port.open({ baudRate: 115200 });
  const reader = port.readable?.getReader();
  try {
    // Opening the port may reset the board; give it time to boot before writing.
    await sleep(BOOT_WAIT_MS);
    const writer = port.writable?.getWriter();
    if (!writer || !reader) throw new Error(translate("errors.portOpen"));
    await writer.write(bytes);
    writer.releaseLock();

    const decoder = new TextDecoder();
    const deadline = Date.now() + RESPONSE_TIMEOUT_MS;
    let pending = "";
    while (Date.now() < deadline) {
      const chunk = await Promise.race([
        reader.read(),
        sleep(Math.max(0, deadline - Date.now())).then(() => null),
      ]);
      if (!chunk || chunk.done) break;
      pending += decoder.decode(chunk.value, { stream: true });
      const lines = pending.split("\n");
      pending = lines.pop() ?? "";
      for (const raw of lines) {
        const line = raw.trim();
        if (!line) continue;
        onLine(line);
        if (line.startsWith("PROVISION ")) return { ok: line.startsWith("PROVISION OK"), line };
      }
    }
    return { ok: false, line: translate("errors.noResponse") };
  } finally {
    await reader?.cancel().catch(() => undefined);
    reader?.releaseLock();
    await port.close().catch(() => undefined);
  }
}
