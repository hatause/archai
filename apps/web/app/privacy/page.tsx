"use client";
import { useTranslations } from "next-intl";
export default function Privacy() {
  const t = useTranslations();
  return (
    <main className="wrap page space-y-6">
      <h1>{t("privacy")}</h1>
      <h3>{t("privacy1")}</h3>
      {[2, 3, 4, 5].map((i) => (
        <p key={i}>{t("privacy" + i)}</p>
      ))}
    </main>
  );
}
