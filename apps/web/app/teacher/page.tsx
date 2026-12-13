"use client";
import { useTranslations } from "next-intl";
import { useState } from "react";
import Link from "next/link";
import { axes } from "../radar";
import { kinds } from "../hero";
const rows = Array.from({ length: 10 }, (_, i) => ({
  id: "A–" + (101 + i),
  kind: kinds[i % 5],
  issue: axes[i % 6],
  errors: axes.map((_, j) => (11 * i + j * 7 + 1) % 5),
}));
export default function Teacher() {
  const t = useTranslations(),
    [issue, set] = useState("all");
  return (
    <main className="page wrap">
      <div className="micro">
        {t("example")} / {t("teacher")}
      </div>
      <div className="row">
        <h1>{t("queue")}</h1>
        <Link className="btn" href="/account">
          {t("pilot")} ↗
        </Link>
      </div>
      <div className="pair align">
        <div>
          <select
            value={issue}
            aria-label={t("all")}
            onChange={(e) => set(e.target.value)}
          >
            {["all", ...axes].map((a) => (
              <option key={a} value={a}>
                {t(a)}
              </option>
            ))}
          </select>
          {rows
            .filter((r) => issue === "all" || issue === r.issue)
            .map((r) => (
              <div className="price text-sm" key={r.id}>
                <em>{r.id}</em>
                {t(r.kind)}
                <span>{t(r.issue)}</span>
              </div>
            ))}
        </div>
        <div className="panel">
          <h3>{t("group")}</h3>
          {axes.map((k, j) => (
            <div key={k}>
              {t(k)}
              <div className="heat">
                {rows.map((r) => (
                  <span
                    key={r.id}
                    title={r.id}
                    style={{
                      background: "rgba(255,105,51," + r.errors[j] / 4 + ")",
                      color: r.errors[j] >= 3 ? "#000" : "#fff",
                    }}
                  >
                    {r.errors[j]}
                  </span>
                ))}
              </div>
            </div>
          ))}
          <h3>
            {t("time")} <em>60%</em>
          </h3>
          <p>{t("groupExample")}</p>
        </div>
      </div>
    </main>
  );
}
