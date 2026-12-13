"use client";
import { useTranslations } from "next-intl";
import { Radar } from "../radar";
import Link from "next/link";
export default function Bureaus() {
  const t = useTranslations();
  return (
    <main className="page wrap">
      <div className="micro">
        {t("example")} / {t("offices")}
      </div>
      <h1>{t("top")}</h1>
      <p>{t("bureauBody")}</p>
      <div className="trio">
        {[
          [97, 93, 87, 99, 90, 84],
          [92, 97, 99, 81, 87, 95],
          [83, 92, 93, 95, 98, 89],
        ].map((values, i) => (
          <article className="panel" key={i}>
            <h3>AM–0{14 + i * 28}</h3>
            <Radar values={values} />
            <div className="tag">
              {t("example")} / {Math.round(values.reduce((a, b) => a + b) / 6)}
              &nbsp;∙&nbsp;100
            </div>
          </article>
        ))}
      </div>
      <Link className="btn primary mt-10" href="/#wait">
        {t("wait")} ↗
      </Link>
    </main>
  );
}
