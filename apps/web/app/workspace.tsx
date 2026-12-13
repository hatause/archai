"use client";
import { useState, useEffect } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useLocale, useTranslations } from "next-intl";
import { Upload, ArrowUpRight, Plus, LoaderCircle, Check } from "lucide-react";
import Link from "next/link";
import {
  api,
  session,
  headers,
  imageUrl,
  Kind,
  Types,
  resultSchema,
  getProgress,
} from "./api";
import { Comparison, usePhoto } from "./compare";
import { kinds } from "./hero";
import type { Locale } from "./messages";

type R = Types["Result"];
function Overlay({ result: r }: { result: R }) {
  const t = useTranslations(),
    [focus, select] = useState(-1),
    [size, resize] = useState([1, 1]);
  const [mode, view] = useState("layer");
  const adjusted = r.alignment === "perspective" || r.alignment === "rotation";
  const { url, isPending } = usePhoto(
    r.image_url && mode === "original"
      ? r.image_url + "?view=original"
      : r.image_url,
  );
  const [w, h] = size;
  const [measured, setMeasured] = useState<string[]>([]);
  const anchors = r.anchors ?? [];
  const pair = measured
    .map((id) => anchors.find((a) => a.id === id)!)
    .filter(Boolean);
  const angle =
    pair.length === 2
      ? Math.abs(((pair[0].angle - pair[1].angle + 270) % 180) - 90)
      : null;
  function measure(id: string) {
    const a = anchors.find((v) => v.id === id);
    if (!a) return;
    setMeasured((ids) =>
      ids.includes(id)
        ? ids.filter((x) => x !== id)
        : a.geometry.type === "line"
          ? [...ids.filter((k) => k.startsWith("L")).slice(-1), id]
          : [id],
    );
  }
  const hasVision = !r.demo && anchors.length > 0 && !!r.image_url;
  return (
    <div>
      {r.alignment !== "off" && (
        <small className="sheet-status">{t("sheet_" + r.alignment)}</small>
      )}
      {(hasVision || adjusted) && (
        <>
          <div className="options mb-3">
            {[
              "layer",
              ...(hasVision ? ["contours"] : []),
              ...(r.bindings?.length ? ["raw"] : []),
              "plain",
              ...(adjusted ? ["original"] : []),
            ].map((k) => (
              <button
                key={k}
                aria-pressed={mode === k}
                onClick={() => {
                  view(k);
                  select(-1);
                }}
              >
                {t(k)}
              </button>
            ))}
          </div>
          <small className="mb-3">
            {mode === "contours"
              ? t("cvHelp")
              : mode === "layer" && hasVision
                ? t("cvHint")
                : null}
          </small>
        </>
      )}
      <div className="board">
        {url ? (
          <div className="paper">
            <img
              src={url}
              alt={t(r.kind)}
              onLoad={(e) =>
                resize([
                  e.currentTarget.naturalWidth,
                  e.currentTarget.naturalHeight,
                ])
              }
            />
            {size[0] > 1 && mode === "contours" && (
              <svg
                className="measure"
                viewBox={"0 0 " + w + " " + h}
                aria-label={t("contours")}
              >
                {anchors.map((anchor) => {
                  const a = anchor.geometry,
                    [p, q] = a.points;
                  const x = p.x * w,
                    y = p.y * h,
                    on = measured.includes(anchor.id);
                  const shape =
                    a.type === "line" ? (
                      <line x1={x} y1={y} x2={q.x * w} y2={q.y * h} />
                    ) : a.type === "ellipse" ? (
                      <ellipse
                        cx={x}
                        cy={y}
                        rx={a.rx * w}
                        ry={a.ry * h}
                        transform={
                          "rotate(" + a.rotation + " " + x + " " + y + ")"
                        }
                      />
                    ) : (
                      <rect
                        x={x}
                        y={y}
                        width={(q.x - p.x) * w}
                        height={(q.y - p.y) * h}
                      />
                    );
                  return (
                    <g
                      key={anchor.id}
                      className={on ? "selected" : ""}
                      onClick={() => measure(anchor.id)}
                    >
                      <title>
                        {anchor.id} · {t(a.type)}
                      </title>
                      {shape}
                      <g className="hit">{shape}</g>
                    </g>
                  );
                })}
              </svg>
            )}
            {size[0] > 1 &&
              (mode === "layer" || mode === "raw") &&
              r.issues.map((issue, i) => {
                const a =
                    (mode === "raw"
                      ? r.bindings?.find((b) => b.issue_id === issue.id)
                          ?.original
                      : null) ?? issue.annotation,
                  [first, last] = a.points,
                  x = first.x * w,
                  y = first.y * h;
                const shape =
                  a.type === "ellipse" ? (
                    <ellipse
                      cx={x}
                      cy={y}
                      rx={a.rx * w}
                      ry={a.ry * h}
                      transform={
                        "rotate(" + a.rotation + " " + x + " " + y + ")"
                      }
                    />
                  ) : a.type === "box" ? (
                    <rect
                      x={Math.min(x, last.x * w)}
                      y={Math.min(y, last.y * h)}
                      width={Math.abs(x - last.x * w)}
                      height={Math.abs(y - last.y * h)}
                    />
                  ) : a.type === "point" ? (
                    <circle cx={x} cy={y} r={w * 0.05} />
                  ) : (
                    <polyline
                      points={a.points
                        .map((p) => [p.x * w, p.y * h].join(","))
                        .join(" ")}
                    />
                  );
                return (
                  <div
                    key={issue.id}
                    className={
                      "mark " +
                      (focus === i ? "chosen " : "") +
                      (!issue.anchor_id || mode === "raw" ? "approx" : "")
                    }
                    style={{ animationDelay: i * 0.26 + "s" }}
                  >
                    <svg viewBox={"0 0 " + w + " " + h} aria-hidden>
                      {shape}
                    </svg>
                    <button
                      type="button"
                      title={issue.title}
                      style={{
                        left: first.x * 100 + "%",
                        top: first.y * 100 + "%",
                      }}
                      aria-label={issue.title}
                      onMouseEnter={() => select(i)}
                      onFocus={() => select(i)}
                      onClick={() => select(i)}
                    >
                      {i + 1}
                    </button>
                  </div>
                );
              })}
            {focus >= 0 && (mode === "layer" || mode === "raw") && (
              <span className="tip">{r.issues[focus].title}</span>
            )}
          </div>
        ) : (
          <p>{isPending && r.image_url ? "…" : t("expired")}</p>
        )}
      </div>
      {mode === "contours" && (
        <div className="instruments">
          <div role="status">
            {pair.map((a) => (
              <span key={a.id}>
                {a.id} · {t(a.geometry.type)}{" "}
                {a.geometry.type === "line" ? a.angle + "°" : ""}{" "}
              </span>
            ))}
            {angle !== null && (
              <p>
                {t("angle")} <em>{angle.toFixed(1)}°</em>
              </p>
            )}
          </div>
          <div className="options mt-3">
            {anchors.map((a) => (
              <button
                key={a.id}
                aria-pressed={measured.includes(a.id)}
                onClick={() => measure(a.id)}
              >
                {a.id}
              </button>
            ))}
          </div>
          {!!measured.length && (
            <button className="mt-3" onClick={() => setMeasured([])}>
              {t("clear")}
            </button>
          )}
        </div>
      )}
      {r.issues.map((a, i) => (
        <button
          key={a.id}
          className={"issue " + (focus === i ? "chosen" : "")}
          onFocus={() => select(i)}
          onMouseEnter={() => select(i)}
          onClick={() => {
            view("layer");
            select(i);
          }}
        >
          <em>0{i + 1}</em>
          <span>
            {a.title}
            {hasVision && (
              <span className="binding">
                {a.anchor_id ? t("matched") + " · " + a.anchor_id : t("approx")}
              </span>
            )}
            <small>{a.explanation}</small>
          </span>
        </button>
      ))}
    </div>
  );
}
function Report({
  r,
  reset,
  recheck,
  open,
}: {
  r: R;
  reset: () => void;
  recheck: () => void;
  open: (id: string) => void;
}) {
  const t = useTranslations();
  const save = useMutation({
    mutationFn: async () =>
      resultSchema.parse(
        (
          await api.POST("/api/v1/analyses/{id}/save", {
            params: { header: headers(), path: { id: r.id } },
          })
        ).data,
      ),
  });
  return (
    <>
      <div className="row">
        <h3>{t(r.kind)}</h3>
        <div className="review-actions">
          {r.image_url && (
            <button className="btn primary small" onClick={recheck}>
              {t("recheck")} <ArrowUpRight size={18} />
            </button>
          )}
          <button className="btn small" onClick={reset}>
            <Plus size={18} />
            {t("retry")}
          </button>
        </div>
      </div>
      {r.demo && (
        <div className="notice">
          {t("demo")} · {t(r.fallback ? "unavailable" : "mock")}
        </div>
      )}
      {!r.demo && (
        <small className="mb-4">
          {t("precision")}{" "}
          {r.references_used.some((id) => id.startsWith("study-")) &&
            t("calibration")}
        </small>
      )}
      {r.quality_warning && (
        <div role="status" className="notice">
          {r.quality_warning}
        </div>
      )}
      {r.comparison && <Comparison r={r} open={open} />}
      <div className="pair align">
        <Overlay result={r} />
        <div className="panel feedback">
          <h2>
            {r.comparison?.match === "recapture" ? (
              <span className="text-xl">{t("reshootLabel")}</span>
            ) : r.quality_warning && !r.overall_score ? (
              t("noScore")
            ) : (
              <>
                {r.overall_score}
                <em> / 100</em>
              </>
            )}
          </h2>
          <details>
            <summary>{t("details")}</summary>
            {r.comparison?.match === "recapture" && (
              <small>
                {t("recapture")} · {r.overall_score}/100
              </small>
            )}
            {r.score_breakdown.map((m) => (
              <div className="row" key={m.criterion}>
                {t(m.criterion)}
                <b>
                  {m.points} / {m.maximum}
                </b>
              </div>
            ))}
          </details>
          {r.fix_plan.length > 0 && <h3>{t("fix")}</h3>}
          {r.fix_plan.map((s) => (
            <div key={s.order}>
              <em>{s.order}.</em> {s.action}
              <small>{s.tool}</small>
            </div>
          ))}
          <h3>{t("exercise")}</h3>
          {r.exercises.map((e, i) => (
            <div key={i}>
              {e.task}{" "}
              <em>
                {e.minutes} {t("minute")}
              </em>
            </div>
          ))}
          {r.tool_advice.map((a, i) => (
            <div key={i}>
              <p>{a.advice}</p>
              <small aria-disabled="true">
                {t("shop")} · {a.product_category}
              </small>
            </div>
          ))}
          {!!r.references_used.length && (
            <details>
              <summary>{t("used")}</summary>
              {r.references_used.map((id) => (
                <a
                  className="block"
                  key={id}
                  href={imageUrl(id)}
                  target="_blank"
                  rel="noreferrer"
                >
                  {id} ↗
                </a>
              ))}
            </details>
          )}
          <small>{r.disclaimer}</small>
          {r.image_url && (
            <button
              className="btn"
              disabled={save.isPending || save.isSuccess || r.saved}
              onClick={() => save.mutate()}
            >
              {t(save.isSuccess || r.saved ? "saved" : "save")}
            </button>
          )}
          {save.isError && <p role="alert">{t("failure")}</p>}
        </div>
      </div>
    </>
  );
}
export default function Workspace({ compact = false }: { compact?: boolean }) {
  const t = useTranslations(),
    locale = useLocale() as Locale,
    q = useQueryClient();
  const [file, pick] = useState<File>(),
    [kind, choose] = useState<Kind>("academic_drawing"),
    [university, uni] = useState(""),
    [selected, show] = useState<R>(),
    [align, setAlign] = useState(true),
    [previous, setPrevious] = useState<R>(),
    [preview, setPreview] = useState("");
  const mode = useQuery({
    queryKey: ["mode"],
    queryFn: async () => (await api.GET("/api/v1/health")).data?.demo ?? true,
  });
  const history = useQuery({
    queryKey: ["progress"],
    queryFn: getProgress,
    enabled: !compact,
  });
  useEffect(() => {
    const k = new URL(location.href).searchParams.get("kind");
    if (!compact && kinds.includes(k as Kind))
      queueMicrotask(() => choose(k as Kind));
  }, [compact]);
  useEffect(() => {
    if (!file) return;
    const src = URL.createObjectURL(file);
    queueMicrotask(() => setPreview(src));
    return () => URL.revokeObjectURL(src);
  }, [file]);
  const review = useMutation({
    mutationFn: async (id?: string) => {
      if (id) {
        const { data } = await api.GET("/api/v1/analyses/{id}", {
          params: { path: { id }, header: headers() },
        });
        resultSchema.parse(data);
        return data!;
      }
      if (!file || file.size > 10485760) throw Error("invalid");
      const { data, response } = await api.POST("/api/v1/analyze", {
        body: {
          kind,
          image: file.name,
          previous_id: previous?.id ?? "",
          auto_align: align,
          session_id: session(),
          lang: locale,
          university,
        },
        bodySerializer: (body) => {
          const form = new FormData();
          for (const [key, value] of Object.entries(body))
            form.append(key, key === "image" ? file : String(value));
          return form;
        },
      });
      if (!response.ok)
        throw Error(
          response.status === 409
            ? "sameImage"
            : response.status === 410
              ? "expired"
              : response.status === 429
                ? "limit"
                : response.status < 500
                  ? "invalid"
                  : "failure",
        );
      resultSchema.parse(data);
      return data!;
    },
    onSuccess: (data) => {
      setPrevious(undefined);
      show(data);
      q.invalidateQueries({ queryKey: ["progress"] });
    },
  });
  const example = useMutation({
    mutationFn: async (i: number) => {
      const id = "study-" + i + "-80",
        res = await fetch(imageUrl(id));
      if (!res.ok) throw Error();
      return {
        file: new File([await res.blob()], id + ".jpg", { type: "image/jpeg" }),
        kind: kinds[i],
      };
    },
    onSuccess: ({ file, kind }) => {
      pick(file);
      choose(kind);
    },
  });
  return (
    <div className="workspace">
      {selected ? (
        <Report
          key={selected.id}
          r={selected}
          open={(id) => review.mutate(id)}
          recheck={() => {
            setPrevious(selected);
            choose(selected.kind);
            setAlign(selected.alignment !== "off");
            pick(undefined);
            show(undefined);
            review.reset();
          }}
          reset={() => {
            show(undefined);
            pick(undefined);
            review.reset();
          }}
        />
      ) : (
        <div className="pair panel upload">
          <label
            className="drop"
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              pick(e.dataTransfer.files[0]);
            }}
          >
            <input
              type="file"
              aria-label={t("choose")}
              accept=".jpg,.jpeg,.webp,.png,.heic,.heif"
              onChange={(e) => pick(e.target.files?.[0])}
            />
            {file && preview && !/\.hei[cf]$/i.test(file.name) ? (
              <img src={preview} alt={file.name} />
            ) : (
              <>
                <Upload size={36} />
                <h3>{t("drop")}</h3>
                <p>{t("formats")}</p>
              </>
            )}
            <span className="btn">
              {file ? <Check size={18} /> : null}
              {file ? file.name : t("choose")}
            </span>
          </label>
          <div className="fields">
            {mode.data && <span className="tag">{t("demo")}</span>}
            {previous && (
              <div className="recheck-hint">
                <h3>{t("recheck")}</h3>
                <p>{t("recheckHelp")}</p>
                <button
                  className="btn small"
                  onClick={() => {
                    show(previous);
                    setPrevious(undefined);
                    review.reset();
                  }}
                >
                  {t("openBefore")}
                </button>
              </div>
            )}
            <label>
              {t("kind")}
              <select
                disabled={!!previous}
                value={kind}
                onChange={(e) => choose(e.target.value as Kind)}
              >
                {kinds.map((k) => (
                  <option key={k} value={k}>
                    {t(k)}
                  </option>
                ))}
              </select>
            </label>
            {kind !== "model_photo" && (
              <label className="align-switch">
                <input
                  type="checkbox"
                  checked={align}
                  onChange={(e) => setAlign(e.target.checked)}
                />
                <span>
                  {t("autoAlign")}
                  <small>{t("alignHint")}</small>
                </span>
              </label>
            )}
            {!previous && (
              <>
                <input
                  placeholder={t("uni")}
                  aria-label={t("uni")}
                  maxLength={100}
                  value={university}
                  onChange={(e) => uni(e.target.value)}
                />
                <div>
                  {t("or")}
                  <div className="samples">
                    {[0, 1, 2].map((i) => (
                      <button
                        key={i}
                        aria-label={t("example") + " " + (i + 1)}
                        disabled={example.isPending}
                        onClick={() => example.mutate(i)}
                      >
                        <img
                          src={imageUrl("study-" + i + "-80")}
                          alt={t(kinds[i])}
                        />
                      </button>
                    ))}
                  </div>
                </div>
              </>
            )}
            <button
              className="btn primary"
              disabled={!file || review.isPending || example.isPending}
              onClick={() => review.mutate(undefined)}
            >
              {review.isPending ? (
                <>
                  <LoaderCircle className="animate-spin" />
                  {t("pending")}
                </>
              ) : (
                <>
                  {t(previous ? "compareNow" : "check")}{" "}
                  <ArrowUpRight size={20} />
                </>
              )}
            </button>
            <Link href="/privacy">
              <small>{t("uploadNotice")}</small>
            </Link>
          </div>
        </div>
      )}
      {(review.isError || example.isError || history.isError) && (
        <div className="notice" role="alert">
          {t(
            ["limit", "invalid", "sameImage", "expired"].includes(
              review.error?.message || "",
            )
              ? review.error!.message
              : "failure",
          )}
        </div>
      )}
      {!compact && (
        <div className="history">
          <div className="row">
            <h3>{t("history")}</h3>
            <Link href="/progress">{t("progress")} ↗</Link>
          </div>
          {history.data?.history.length === 0 && <p>{t("empty")}</p>}
          {history.data?.history
            .slice()
            .reverse()
            .map((h) => (
              <button
                className="price"
                key={h.id}
                disabled={review.isPending}
                onClick={() => {
                  review.mutate(h.id);
                  window.scrollTo(0, 0);
                }}
              >
                <div>
                  {t(h.kind)} {h.previous_id && <small>{t("compare")}</small>}
                </div>{" "}
                {h.demo && <small>{t("demo")}</small>}
                <span>{new Date(h.date).toLocaleDateString(locale)}</span>
                {h.recapture ? t("reshootLabel") : h.score + "/100"}
              </button>
            ))}
        </div>
      )}
    </div>
  );
}
