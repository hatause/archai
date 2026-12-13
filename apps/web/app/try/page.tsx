"use client";
import { useTranslations } from "next-intl";
import Workspace from "../workspace";
export default function Try() {
  const t = useTranslations();
  return (
    <main className="wrap page">
      <h1>{t("review")}</h1>
      <Workspace />
    </main>
  );
}
