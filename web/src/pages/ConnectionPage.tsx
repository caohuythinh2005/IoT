import { useState, type FormEvent } from "react";
import { Badge } from "../components/Badge";
import { ErrorNote } from "../components/ErrorNote";
import { Icon, type IconName } from "../components/Icon";
import { PageHeader } from "../components/PageHeader";
import { useConnection, useDevice } from "../hooks/queries";
import { useT } from "../i18n";
import { formatUtcIso } from "../lib/labels";
import { provisionOverUsb, serialSupported, type ProvisionConfig } from "../lib/serial";

type NodeState = "ok" | "bad" | "neutral";

function LinkNode({ icon, title, state, text }: { icon: IconName; title: string; state: NodeState; text: string }) {
  return (
    <div className={`link-node ${state}`}>
      <span className="link-icon"><Icon name={icon} size={22} /></span>
      <strong>{title}</strong>
      <Badge tone={state}>{text}</Badge>
    </div>
  );
}

const URI = /^mqtts?:\/\/\S+$/;

function ProvisionForm({ defaults }: { defaults: { deviceId: string; uri: string } }) {
  const t = useT();
  // Credentials live only in this component's state: never stored, never sent to the backend.
  const [form, setForm] = useState<ProvisionConfig>({
    device_id: defaults.deviceId, ssid: "", password: "", mqtt_uri: "", mqtt_user: "", mqtt_password: "", demo_mode: false,
  });
  const [busy, setBusy] = useState(false);
  const [log, setLog] = useState<string[]>([]);
  const [result, setResult] = useState<{ ok: boolean; text: string } | null>(null);
  const [error, setError] = useState<unknown>(null);
  const supported = serialSupported();
  const set = <K extends keyof ProvisionConfig>(key: K, value: ProvisionConfig[K]) => setForm({ ...form, [key]: value });
  const uriBad = form.mqtt_uri !== "" && !URI.test(form.mqtt_uri);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setLog([]);
    setResult(null);
    setError(null);
    try {
      const r = await provisionOverUsb(form, (line) => setLog((l) => [...l.slice(-199), line]));
      setResult({ ok: r.ok, text: r.ok ? t("connection.ok") : t("connection.fail", { line: r.line }) });
      if (r.ok) setForm((f) => ({ ...f, password: "", mqtt_password: "" }));
    } catch (err) {
      // Closing the port picker is not an error worth a red banner.
      setError(err instanceof DOMException && err.name === "NotFoundError" ? new Error(t("errors.noPort")) : err);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="card">
      <div className="step-head"><span className="step-num"><Icon name="usb" size={18} /></span>
        <div><h2>{t("connection.usbTitle")}</h2><p className="hint">{t("connection.usbIntro")}</p></div></div>
      {!supported && <p className="callout bad"><Icon name="alert" />{t("connection.unsupported")}</p>}
      <form onSubmit={onSubmit} className="stack">
        <div className="form-grid">
          <label>{t("connection.deviceId")}
            <input value={form.device_id} onChange={(e) => set("device_id", e.target.value)} maxLength={63} required
              pattern="[A-Za-z0-9_\-]+" />
          </label>
          <span />
          <label>{t("connection.ssid")}
            <input value={form.ssid} onChange={(e) => set("ssid", e.target.value)} maxLength={32} required autoComplete="off" />
            <small>{t("connection.wifiHint")}</small>
          </label>
          <label>{t("connection.wifiPassword")}
            <input type="password" value={form.password} onChange={(e) => set("password", e.target.value)} maxLength={64}
              autoComplete="new-password" />
          </label>
          <label className="span-2">{t("connection.mqttUri")}
            <div className="row">
              <input value={form.mqtt_uri} onChange={(e) => set("mqtt_uri", e.target.value.trim())} maxLength={191} required
                placeholder="mqtt://192.168.1.10:1883" aria-invalid={uriBad} />
              {defaults.uri && <button type="button" className="btn ghost sm" onClick={() => set("mqtt_uri", defaults.uri)}>
                {t("connection.useServer")}</button>}
            </div>
            <small className={uriBad ? "error-text" : ""}>{uriBad ? t("connection.uriInvalid") : t("connection.mqttUriHint")}</small>
          </label>
          <label><span>{t("connection.mqttUser")} <span className="hint">({t("connection.optional")})</span></span>
            <input value={form.mqtt_user} onChange={(e) => set("mqtt_user", e.target.value)} maxLength={64} autoComplete="off" />
          </label>
          <label><span>{t("connection.mqttPassword")} <span className="hint">({t("connection.optional")})</span></span>
            <input type="password" value={form.mqtt_password} onChange={(e) => set("mqtt_password", e.target.value)} maxLength={128}
              autoComplete="new-password" />
          </label>
        </div>
        <label className="check"><input type="checkbox" checked={form.demo_mode}
          onChange={(e) => set("demo_mode", e.target.checked)} />{t("connection.demoMode")}</label>
        <ul className="notes">
          <li>{t("connection.rules")}</li>
          <li>{t("connection.privacy")}</li>
        </ul>
        <ErrorNote error={error} />
        {result && <p className={`callout ${result.ok ? "ok" : "bad"}`}><Icon name={result.ok ? "check" : "alert"} />{result.text}</p>}
        <div className="row end">
          <button className="btn primary" disabled={!supported || busy || uriBad}>
            <Icon name="usb" size={16} />{t(busy ? "connection.flashing" : "connection.submit")}
          </button>
        </div>
      </form>
      {log.length > 0 && (
        <details className="serial-log" open>
          <summary>{t("connection.log")}</summary>
          <pre>{log.join("\n")}</pre>
        </details>
      )}
    </section>
  );
}

export function ConnectionPage() {
  const t = useT();
  const connection = useConnection();
  const device = useDevice();
  const c = connection.data;
  const d = device.data;
  // The board cannot reach a broker bound to 127.0.0.1, so offer the server's host only when it is not loopback.
  const loopback = !c || /^(127\.|localhost$|::1$)/.test(c.broker_host);
  const serverUri = c && !loopback ? `${c.broker_tls ? "mqtts" : "mqtt"}://${c.broker_host}:${c.broker_port}` : "";

  return (
    <>
      <PageHeader title={t("nav.connection")} subtitle={t("connection.subtitle")} />
      <ErrorNote error={connection.error} />
      <section className="card">
        <h2>{t("connection.status")}</h2>
        <div className="link-chain">
          <LinkNode icon="server" title={t("connection.server")} state={connection.isError ? "bad" : c ? "ok" : "neutral"}
            text={t(connection.isError ? "connection.disconnected" : "connection.connected")} />
          <span className={`link-wire ${c?.mqtt_connected ? "ok" : "bad"}`} />
          <LinkNode icon="wifi" title={t("connection.broker")} state={c ? (c.mqtt_connected ? "ok" : "bad") : "neutral"}
            text={t(c?.mqtt_connected ? "connection.connected" : "connection.disconnected")} />
          <span className={`link-wire ${c?.device_online ? "ok" : "bad"}`} />
          <LinkNode icon="cabinet" title={t("connection.device")} state={c ? (c.device_online ? "ok" : "bad") : "neutral"}
            text={t(c?.device_online ? "connection.online" : c?.last_heartbeat ? "connection.offline" : "connection.never")} />
        </div>
        <dl className="kv cols">
          <dt>{t("connection.broker")}</dt><dd className="mono">{c ? `${c.broker_host}:${c.broker_port}` : "—"}</dd>
          <dt>{t("connection.tls")}</dt><dd>{c ? t(c.broker_tls ? "connection.tlsOn" : "connection.tlsOff") : "—"}</dd>
          <dt>{t("connection.protocol")}</dt><dd>{c ? t("connection.schema", { v: c.schema_version }) : "—"}</dd>
          <dt>{t("connection.deviceId")}</dt><dd className="mono">{c?.device_id ?? "—"}</dd>
          <dt>{t("connection.heartbeat")}</dt>
          <dd>{formatUtcIso(c?.last_heartbeat)}{c?.heartbeat_age_s != null && <span className="hint"> · {t("connection.ago", { s: c.heartbeat_age_s })}</span>}</dd>
          <dt>{t("connection.firmware")}</dt><dd>{d?.fw_ver ?? "—"}</dd>
          <dt>{t("connection.ip")}</dt><dd className="mono">{d?.ip ?? "—"}</dd>
          <dt>{t("connection.mac")}</dt><dd className="mono">{d?.mac ?? "—"}</dd>
          <dt>{t("connection.slots")}</dt><dd>{d?.total_slots ?? "—"}</dd>
        </dl>
      </section>
      <ProvisionForm key={c?.device_id ?? "none"} defaults={{ deviceId: c?.device_id ?? "smart-locker-01", uri: serverUri }} />
    </>
  );
}
