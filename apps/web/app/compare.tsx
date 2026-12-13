"use client";
import { useState, useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { useTranslations } from "next-intl";
import { ChevronsLeftRight, ScanLine } from "lucide-react";
import { api, headers, resultSchema, Types } from "./api";

type Review = Types["Result"];
export function usePhoto(path: string | null) {
  const { data, isPending } = useQuery({
    queryKey: ["photo", path],
    enabled: !!path,
    gcTime: 0,
    staleTime: Infinity,
    retry: 0,
    queryFn: async () => {
      const response = await fetch(path!, {
        headers: headers(),
        cache: "no-store",
      });
      if (!response.ok) throw Error();
      return response.blob();
    },
  });
  const [loaded, set] = useState<{ path: string | null; url: string }>();
  useEffect(() => {
    if (!data) return;
    const url = URL.createObjectURL(data);
    queueMicrotask(() => set({ path, url }));
    return () => URL.revokeObjectURL(url);
  }, [data, path]);
  return {
    url: loaded?.path === path ? loaded.url : undefined,
    isPending: !!path && (isPending || (!!data && loaded?.path !== path)),
  };
}

export function Comparison({
  r,
  open,
}: {
  r: Review;
  open: (id: string) => void;
}) {
  const t = useTranslations(),
    c = r.comparison!,
    id = c.previous_id;
  const { data: before, isPending } = useQuery({
    queryKey: ["before", id],
    queryFn: async () => {
      const { data } = await api.GET("/api/v1/analyses/{id}", {
        params: { path: { id }, header: headers() },
      });
      resultSchema.parse(data);
      return data!;
    },
  });
  const [split, set] = useState(50),
    [overlay, toggle] = useState(c.match !== "unverified");
  const canOverlay = c.match !== "unverified" && !!r.image_url;
  const old = usePhoto(
    !before?.image_url
      ? null
      : overlay && canOverlay
        ? r.image_url + "?view=registered"
        : before.image_url,
  );
  const current = usePhoto(r.image_url);
  if (!before) return <p role="status">{isPending ? "…" : t("failure")}</p>;
  const scored =
    c.match === "registered" &&
    before.demo === r.demo &&
    !r.fallback &&
    !before.fallback &&
    !!before.overall_score &&
    !!r.overall_score &&
    before.score_breakdown.length === r.score_breakdown.length &&
    before.score_breakdown.every((m) =>
      r.score_breakdown.some(
        (n) => m.criterion === n.criterion && m.maximum === n.maximum,
      ),
    );
  const diff = r.overall_score - before.overall_score;
  const conflict =
    scored &&
    diff < 0 &&
    !!c.findings?.length &&
    c.findings.every((f) => f.status === "improved");
  const signed = (n: number) => (n > 0 ? "+" : "") + n;
  return (
    <section className="comparison panel" aria-label={t("compare")}>
      <div className="row">
        <h3>
          <ScanLine aria-hidden />
          {t("compare")}
        </h3>
        {canOverlay && (
          <div className="options">
            <button aria-pressed={overlay} onClick={() => toggle(true)}>
              {t("swipe")}
            </button>
            <button aria-pressed={!overlay} onClick={() => toggle(false)}>
              {t("side")}
            </button>
          </div>
        )}
      </div>
      <div className="pair align">
        <div>
          {!old.url || !current.url ? (
            <p>{old.isPending || current.isPending ? "…" : t("expired")}</p>
          ) : overlay && canOverlay ? (
            <div className="swipe">
              <img src={current.url} alt={t("after")} />
              <img
                className="old"
                src={old.url}
                alt={t("before")}
                style={{ clipPath: "inset(0 " + (100 - split) + "% 0 0)" }}
              />
              <div className="divider" style={{ left: split + "%" }}>
                <ChevronsLeftRight />
              </div>
              <input
                aria-label={t("swipe")}
                type="range"
                min="0"
                max="100"
                value={split}
                onChange={(e) => set(Number(e.target.value))}
              />
              <b>{t("before")}</b>
              <b>{t("after")}</b>
            </div>
          ) : (
            <div className="beside">
              {[old.url, current.url].map((url, i) => (
                <figure key={i}>
                  <figcaption>{t(i ? "after" : "before")}</figcaption>
                  <img src={url} alt={t(i ? "after" : "before")} />
                </figure>
              ))}
            </div>
          )}
          <button className="btn small mt-4" onClick={() => open(id)}>
            ← {t("openBefore")}
          </button>
        </div>
        <div>
          {scored && (
            <>
              <div className="scoreChange">
                <span>
                  {before.overall_score} → {r.overall_score}
                </span>
                <em>{signed(diff)}</em>
              </div>
              <small>{t(r.demo ? "mock" : "changeNotice")}</small>
              {conflict && <p className="notice">{t("conflict")}</p>}
              <table>
                <thead>
                  <tr>
                    <th>{t("criterionLabel")}</th>
                    <th>{t("before")}</th>
                    <th>{t("after")}</th>
                    <th>Δ</th>
                  </tr>
                </thead>
                <tbody>
                  {r.score_breakdown.map((m) => {
                    const n = before.score_breakdown.find(
                      (v) => v.criterion === m.criterion,
                    )!;
                    return (
                      <tr key={m.criterion}>
                        <td>{t(m.criterion)}</td>
                        <td>{n.points}</td>
                        <td>{m.points}</td>
                        <td>{signed(m.points - n.points)}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </>
          )}
          <p className="notice">
            {t(c.match === "registered" && !scored ? "noDelta" : c.match)}
          </p>
          {before.issues.length > 0 && <h3>{t("priorIssues")}</h3>}
          {before.issues.map((issue) => {
            const f = c.findings?.find((x) => x.issue_id === issue.id);
            return (
              <div className="prior" key={issue.id}>
                <em>{t(f?.status ?? "checkByHand")}</em>
                <p>{issue.title}</p>
                <small>{f?.evidence ?? issue.explanation}</small>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
