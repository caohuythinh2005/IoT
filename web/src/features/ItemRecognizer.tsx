import { useEffect, useRef, useState } from "react";
import { ErrorNote } from "../components/ErrorNote";
import { Icon } from "../components/Icon";
import { translate, useT } from "../i18n";
import { COCO_ITEMS, PARCEL_PRESETS, type ItemKind } from "../lib/items";
import { detectObjects, loadDetector, type DetectedObject } from "../lib/vision";

type Source = "camera" | "photo" | "preset";

interface Props {
  /** Called with the chosen kind; the caller fills in the size fields from it. */
  onPick: (kind: ItemKind, confidence?: number) => void;
}

interface Found { object: DetectedObject; kind: ItemKind | undefined }

/** Draws the analysed frame and the detection boxes. */
function paint(canvas: HTMLCanvasElement, source: CanvasImageSource, width: number, height: number, found: Found[]) {
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  ctx.drawImage(source, 0, 0, width, height);
  ctx.lineWidth = Math.max(2, width / 320);
  ctx.font = `${Math.max(14, width / 40)}px system-ui, sans-serif`;
  found.forEach(({ object, kind }, i) => {
    const [x, y, w, h] = object.bbox;
    const color = kind?.allowed === false ? "#e5484d" : i === 0 ? "#3b82f6" : "#f5a524";
    ctx.strokeStyle = color;
    ctx.strokeRect(x, y, w, h);
    const text = `${kind ? translate(`items.${kind.id}`) : object.class} ${Math.round(object.score * 100)}%`;
    const pad = 6;
    const tw = ctx.measureText(text).width + pad * 2;
    const th = parseInt(ctx.font, 10) + pad;
    ctx.fillStyle = color;
    ctx.fillRect(x, Math.max(0, y - th), tw, th);
    ctx.fillStyle = "#fff";
    ctx.fillText(text, x + pad, Math.max(0, y - th) + th - pad);
  });
}

export function ItemRecognizer({ onPick }: Props) {
  const t = useT();
  const [source, setSource] = useState<Source>("photo");
  const [status, setStatus] = useState<"idle" | "loading" | "ready" | "working">("idle");
  const [error, setError] = useState<unknown>(null);
  const [found, setFound] = useState<Found[] | null>(null);
  const video = useRef<HTMLVideoElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const stream = useRef<MediaStream | null>(null);

  const stopCamera = () => {
    stream.current?.getTracks().forEach((t) => t.stop());
    stream.current = null;
  };
  useEffect(() => stopCamera, []);

  useEffect(() => {
    if (source !== "camera") { stopCamera(); return; }
    let cancelled = false;
    setError(null);
    navigator.mediaDevices?.getUserMedia({ video: { facingMode: "environment", width: { ideal: 1280 } }, audio: false })
      .then((s) => {
        if (cancelled) { s.getTracks().forEach((t) => t.stop()); return; }
        stream.current = s;
        if (video.current) { video.current.srcObject = s; void video.current.play(); }
      })
      .catch(() => setError(new Error(translate("errors.camera"))));
    return () => { cancelled = true; stopCamera(); };
  }, [source]);

  async function analyse(image: HTMLImageElement | HTMLVideoElement, width: number, height: number) {
    setError(null);
    setStatus(status === "idle" ? "loading" : "working");
    try {
      // Run on a still frame so the boxes match the picture shown.
      const frame = document.createElement("canvas");
      frame.width = width;
      frame.height = height;
      frame.getContext("2d")?.drawImage(image, 0, 0, width, height);
      const objects = await detectObjects(frame);
      const result = objects.map((object) => ({ object, kind: COCO_ITEMS[object.class] }));
      setFound(result);
      if (canvas.current) paint(canvas.current, frame, width, height, result);
      const top = result.find((r) => r.kind?.allowed);
      if (top?.kind) onPick(top.kind, top.object.score);
      setStatus("ready");
    } catch (err) {
      setError(new Error(translate("errors.model")));
      setStatus("idle");
    }
  }

  function onFile(file: File | undefined) {
    if (!file) return;
    const url = URL.createObjectURL(file);
    const img = new Image();
    img.onload = () => {
      const scale = Math.min(1, 1280 / Math.max(img.naturalWidth, img.naturalHeight));
      void analyse(img, Math.round(img.naturalWidth * scale), Math.round(img.naturalHeight * scale))
        .finally(() => URL.revokeObjectURL(url));
    };
    img.src = url;
  }

  const busy = status === "loading" || status === "working";

  return (
    <div className="recognizer">
      <div className="segmented" role="tablist">
        {([["photo", "upload"], ["camera", "camera"], ["preset", "ruler"]] as const)
          .map(([key, icon]) => (
            <button key={key} type="button" role="tab" aria-selected={source === key}
              className={source === key ? "active" : ""} onClick={() => { setSource(key); setFound(null); }}>
              <Icon name={icon} size={16} />{t(`recognizer.${key}`)}
            </button>
          ))}
      </div>

      {source === "preset" ? (
        <div className="preset-grid">
          {PARCEL_PRESETS.map((p) => (
            <button key={p.id} type="button" className="preset" onClick={() => onPick(p)}>
              <strong>{t(`items.${p.id}`)}</strong>
              <span>{p.size.length_mm}×{p.size.width_mm}×{p.size.height_mm} mm</span>
            </button>
          ))}
        </div>
      ) : (
        <>
          <div className="viewport">
            {source === "camera" && <video ref={video} muted playsInline className={found ? "hidden" : ""} />}
            <canvas ref={canvas} className={found ? "" : "hidden"} />
            {source === "photo" && !found && (
              <label className="dropzone">
                <Icon name="upload" size={28} />
                <strong>{t("recognizer.drop")}</strong>
                <span>{t("recognizer.privacy")}</span>
                <input type="file" accept="image/*" capture="environment" onChange={(e) => onFile(e.target.files?.[0])} />
              </label>
            )}
            {busy && <div className="viewport-busy">{t(status === "loading" ? "recognizer.loadingModel" : "recognizer.detecting")}</div>}
          </div>
          <div className="row">
            {source === "camera" && (found ? (
              <button type="button" className="btn ghost" onClick={() => setFound(null)}><Icon name="refresh" size={16} /> {t("recognizer.retake")}</button>
            ) : (
              <button type="button" className="btn primary" disabled={busy}
                onClick={() => video.current && video.current.videoWidth > 0 &&
                  analyse(video.current, video.current.videoWidth, video.current.videoHeight)}>
                <Icon name="camera" size={16} /> {t("recognizer.capture")}
              </button>
            ))}
            {source === "photo" && found && (
              <button type="button" className="btn ghost" onClick={() => setFound(null)}><Icon name="upload" size={16} /> {t("recognizer.otherPhoto")}</button>
            )}
            {status === "idle" && (
              <button type="button" className="btn link" onClick={() => { setStatus("loading"); loadDetector()
                .then(() => setStatus("ready")).catch((e: unknown) => { setError(e); setStatus("idle"); }); }}>
                {t("recognizer.preload")}
              </button>
            )}
          </div>
          {found && (found.length === 0 ? (
            <p className="hint">{t("recognizer.nothing")}</p>
          ) : (
            <div className="chips">
              {found.map(({ object, kind }, i) => (
                <button key={i} type="button" disabled={!kind?.allowed}
                  className={`chip${kind?.allowed === false ? " bad" : ""}`}
                  onClick={() => kind && onPick(kind, object.score)}
                  title={t(kind?.allowed === false ? "recognizer.notAllowed" : "recognizer.useTypical")}>
                  {kind ? t(`items.${kind.id}`) : object.class} · {Math.round(object.score * 100)}%
                </button>
              ))}
            </div>
          ))}
        </>
      )}
      <ErrorNote error={error} />
    </div>
  );
}
