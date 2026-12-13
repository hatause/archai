"use client";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { useTranslations, useLocale } from "next-intl";
import { getProgress } from "../api";
import { axes, Radar } from "../radar";
export default function Progress() {
  const t = useTranslations(),
    locale = useLocale();
  const { data, isError, isPending } = useQuery({
    queryKey: ["progress"],
    queryFn: getProgress,
  });
  const history = data?.history.filter((item) => !item.recapture) || [];
  const values = axes.map(
    (k) => history.findLast((h) => h.skills[k] != null)?.skills[k] || 0,
  );
  return (
    <main className="page wrap">
      <div className="row">
        <h1>{t("progress")}</h1>
        <Link className="btn" href="/account">
          {t("account")} ↗
        </Link>
      </div>
      {isPending ? (
        "…"
      ) : isError ? (
        <p role="alert">{t("failure")}</p>
      ) : !history.length ? (
        <p>{t("empty")}</p>
      ) : (
        <>
          <div className="pair panel trajectory">
            <Radar values={values} />
            <div>
              <div className="micro">
                {history.some((h) => h.demo) && t("demo")}
              </div>
              <h3>{t("exercise")}</h3>
              {data?.exercises.map((e, i) => (
                <p className="my-5" key={i}>
                  {e.task}{" "}
                  <em>
                    {e.minutes} {t("minute")}
                  </em>
                </p>
              ))}
            </div>
          </div>
          <h3 className="mt-12 mb-6">{t("skills")}</h3>
          {history
            .slice()
            .reverse()
            .map((h) => (
              <details key={h.id} className="py-3 border-b border-white/20">
                <summary>
                  {new Date(h.date).toLocaleDateString(locale)} · {t(h.kind)} ·{" "}
                  {h.score}/100 {h.demo && t("demo")}
                </summary>
                {Object.entries(h.skills).map(([k, v]) => (
                  <div className="meter" key={k}>
                    {t(k)}
                    <meter min="0" max="100" value={v} aria-label={t(k)} />
                    {v}
                  </div>
                ))}
              </details>
            ))}
        </>
      )}
      <Link href="/try" className="btn primary mt-8">
        {t("check")} ↗
      </Link>
    </main>
  );
}
