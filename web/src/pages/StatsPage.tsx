import { useState } from "react";
import type { DayStats } from "../api/types";
import { ErrorNote } from "../components/ErrorNote";
import { Badge } from "../components/Badge";
import { PageHeader } from "../components/PageHeader";
import { useStats } from "../hooks/queries";
import { intlLocale, useT, type MessageKey } from "../i18n";
import { formatUtcIso } from "../lib/labels";

const RANGES = [[7, "stats.days7"], [30, "stats.days30"], [90, "stats.days90"]] as const;

interface Series { key: keyof Omit<DayStats, "date">; label: MessageKey; color: string }

/** Smallest "nice" axis maximum at or above `value`, so gridlines land on whole numbers. */
function niceMax(value: number): number {
  if (value <= 4) return Math.max(2, Math.ceil(value / 2) * 2);
  const step = 10 ** Math.floor(Math.log10(value));
  return [1, 2, 2.5, 5, 10].map((m) => m * step).find((m) => m >= value) ?? value;
}

const dayLabel = (iso: string) =>
  new Date(`${iso}T00:00:00`).toLocaleDateString(intlLocale(), { day: "2-digit", month: "2-digit" });

/** Grouped bars per day on one shared axis, with a hover tooltip per day. */
function DailyBars({ days, series }: { days: DayStats[]; series: Series[] }) {
  const t = useT();
  const [hover, setHover] = useState<number | null>(null);
  const max = niceMax(Math.max(0, ...days.flatMap((d) => series.map((s) => d[s.key]))));
  const every = days.length <= 10 ? 1 : days.length <= 31 ? 5 : 15;
  const active = hover === null ? null : days[hover];

  return (
    <div className="chart">
      {series.length > 1 && (
        <ul className="chart-legend">
          {series.map((s) => <li key={s.key}><i style={{ background: s.color }} />{t(s.label)}</li>)}
        </ul>
      )}
      <div className="chart-plot">
        <div className="chart-axis">{[max, max / 2, 0].map((v) => <span key={v}>{v}</span>)}</div>
        <div className="chart-area" onMouseLeave={() => setHover(null)}>
          <div className="chart-grid"><i /><i /><i /></div>
          {days.map((d, i) => (
            <div key={d.date} className={`chart-day${hover === i ? " hover" : ""}`} onMouseEnter={() => setHover(i)}>
              <div className="chart-bars">
                {series.map((s) => (
                  <span key={s.key} style={{ height: `${(d[s.key] / max) * 100}%`, background: s.color }} />
                ))}
              </div>
              <span className="chart-x">{i % every === 0 || i === days.length - 1 ? dayLabel(d.date) : ""}</span>
            </div>
          ))}
          {active && hover !== null && (
            <div className="chart-tip" style={{ left: `${((hover + 0.5) / days.length) * 100}%` }}>
              <strong>{new Date(`${active.date}T00:00:00`).toLocaleDateString(intlLocale())}</strong>
              {series.map((s) => (
                <span key={s.key}><i style={{ background: s.color }} />{t(s.label)}: <b>{active[s.key]}</b></span>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function DailyTable({ days, series }: { days: DayStats[]; series: Series[] }) {
  const t = useT();
  return (
    <div className="table-scroll chart-table">
      <table className="table">
        <thead><tr><th>{t("stats.date")}</th>{series.map((s) => <th key={s.key}>{t(s.label)}</th>)}</tr></thead>
        <tbody>
          {[...days].reverse().map((d) => (
            <tr key={d.date}><td>{dayLabel(d.date)}</td>{series.map((s) => <td key={s.key}>{d[s.key]}</td>)}</tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function ChartCard({ title, days, series, total }: { title: string; days: DayStats[]; series: Series[]; total: string }) {
  const t = useT();
  const [table, setTable] = useState(false);
  return (
    <section className="card">
      <div className="card-head">
        <div><h2>{title}</h2><p className="hint">{total}</p></div>
        <button type="button" className="btn ghost sm" onClick={() => setTable(!table)}>
          {t(table ? "stats.showChart" : "stats.showTable")}</button>
      </div>
      {table ? <DailyTable days={days} series={series} /> : <DailyBars days={days} series={series} />}
    </section>
  );
}

export function StatsPage() {
  const t = useT();
  const [days, setDays] = useState(30);
  const { data, error, isLoading } = useStats(days);

  const duration = (minutes: number | null) => minutes === null ? "—"
    : minutes < 120 ? t("stats.minutes", { n: Math.round(minutes) }) : t("stats.hours", { n: (minutes / 60).toFixed(1) });
  const eventLabel = (type: string) => {
    const key = `stats.event.${type}` as MessageKey;
    const text = t(key);
    return text === key ? type : text;
  };

  const flow: Series[] = [
    { key: "deposits", label: "stats.deposits", color: "var(--series-1)" },
    { key: "pickups", label: "stats.pickups", color: "var(--series-2)" },
  ];
  const failures: Series[] = [{ key: "connection_failures", label: "stats.failures", color: "var(--series-8)" }];
  const slotMax = Math.max(1, ...(data?.by_slot ?? []).map((s) => s.deposits));

  return (
    <>
      <PageHeader title={t("stats.title")} subtitle={t("stats.subtitle")}
        actions={
          <div className="segmented" role="tablist">
            {RANGES.map(([n, label]) => (
              <button key={n} type="button" role="tab" aria-selected={days === n}
                className={days === n ? "active" : ""} onClick={() => setDays(n)}>{t(label)}</button>
            ))}
          </div>
        } />
      <ErrorNote error={error} />
      {isLoading && <p className="empty">{t("common.loading")}</p>}
      {data && (
        <>
          <div className="tiles stats-tiles">
            <div className="tile tone-info"><span>{t("stats.todayDeposits")}</span><strong>{data.today.deposits}</strong></div>
            <div className="tile tone-info"><span>{t("stats.monthDeposits")}</span><strong>{data.month.deposits}</strong></div>
            <div className="tile tone-ok"><span>{t("stats.monthPickups")}</span><strong>{data.month.pickups}</strong></div>
            <div className="tile tone-warn"><span>{t("stats.uncollected")}</span><strong>{data.uncollected_now}</strong>
              <small>{t("stats.uncollectedHint")}</small></div>
            <div className="tile tone-bad"><span>{t("stats.connectionFailures")}</span><strong>{data.month.connection_failures}</strong></div>
            <div className="tile tone-neutral"><span>{t("stats.avgPickup")}</span><strong>{duration(data.month.avg_pickup_minutes)}</strong>
              <small>{t("stats.avgPickupHint")}</small></div>
            <div className="tile tone-bad"><span>{t("stats.faults")}</span><strong>{data.month.faults}</strong></div>
            <div className="tile tone-neutral"><span>{t("stats.cancelled")}</span><strong>{data.month.cancelled}</strong></div>
          </div>

          <ChartCard title={t("stats.dailyTitle")} days={data.daily} series={flow}
            total={`${t("stats.total", { days, n: data.range.deposits })} ${t("stats.deposits").toLowerCase()} · ${data.range.pickups} ${t("stats.pickups").toLowerCase()}`} />

          <div className="stats-row">
            <ChartCard title={t("stats.connTitle")} days={data.daily} series={failures}
              total={t("stats.total", { days, n: data.range.connection_failures })} />

            <section className="card">
              <h2>{t("stats.bySlot")}</h2>
              {data.by_slot.length === 0 ? <p className="empty">{t("stats.noData")}</p> : (
                <ul className="hbars">
                  {data.by_slot.map((s) => (
                    <li key={s.slot_id}>
                      <span>{t("slot.title", { id: s.slot_id })}</span>
                      <div><i style={{ width: `${(s.deposits / slotMax) * 100}%` }} /></div>
                      <b>{s.deposits}</b>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>

          <section className="card">
            <h2>{t("stats.recentConn")}</h2>
            {data.recent_connection_events.length === 0 ? <p className="empty">{t("stats.noConn")}</p> : (
              <table className="table">
                <thead><tr><th>{t("logs.time")}</th><th>{t("logs.event")}</th><th>{t("logs.details")}</th></tr></thead>
                <tbody>
                  {data.recent_connection_events.map((e, i) => (
                    <tr key={i}>
                      <td>{formatUtcIso(e.timestamp)}</td>
                      <td><Badge tone={e.event_type === "DEVICE_ONLINE" ? "ok" : "bad"}>{eventLabel(e.event_type)}</Badge></td>
                      <td className="mono">{e.details ?? ""}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>
          <p className="hint">{t("stats.historyNote")}</p>
        </>
      )}
    </>
  );
}
