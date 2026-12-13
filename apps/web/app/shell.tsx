"use client";
import { NextIntlClientProvider, useTranslations } from "next-intl";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState, useEffect } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  ArrowUpRight,
  Globe2,
  UserRound,
  ChevronDown,
  Menu,
  X,
} from "lucide-react";
import { messages, languages, Locale } from "./messages";
function Brand() {
  return (
    <Link href="/" className="brand">
      <svg width="40" height="38" viewBox="0 0 40 38" fill="none" aria-hidden>
        <path
          stroke="currentColor"
          strokeWidth="2.2"
          d="M2 31 17 4l7 4-14 25-8-2ZM17 4v16m0 1 9 12h11L24 8m-5 16-6 9m4-13 14 5"
        />
      </svg>
      ArchMentor<span>AI</span>
    </Link>
  );
}
function Navigation({
  lang,
  change,
}: {
  lang: Locale;
  change: (l: Locale) => void;
}) {
  const t = useTranslations(),
    [open, toggle] = useState(false),
    path = usePathname();
  const switcher = (
    <label className="switch">
      <Globe2 size={17} />
      <select
        value={lang}
        aria-label={t("language")}
        onChange={(e) => change(e.target.value as Locale)}
      >
        {languages.map((l) => (
          <option key={l} value={l}>
            {l.toUpperCase()}
          </option>
        ))}
      </select>
      <ChevronDown size={14} />
    </label>
  );
  return (
    <>
      <header>
        <div className="wrap bar">
          <Brand />
          <nav className={open ? "opened" : ""}>
            {["how", "refs", "pricing", "partners"].map((i) => (
              <Link key={i} href={"/#" + i} onClick={() => toggle(false)}>
                {t(i)}
              </Link>
            ))}
            {(path !== "/" || open) && (
              <Link href="/progress" onClick={() => toggle(false)}>
                {t("progress")}
              </Link>
            )}
          </nav>
          <div className="tools">
            {switcher}
            <Link
              className="identity"
              aria-label={t("account")}
              title={t("account")}
              href="/account"
              onClick={() => toggle(false)}
            >
              <UserRound size={20} />
            </Link>
            <Link className="btn small" href="/try">
              {t("start")} <ArrowUpRight size={17} />
            </Link>
            <button
              className="menu"
              aria-label={t("menu")}
              aria-expanded={open}
              onClick={() => toggle(!open)}
            >
              {open ? <X /> : <Menu />}
            </button>
          </div>
        </div>
      </header>
    </>
  );
}
function Footer({
  lang,
  change,
}: {
  lang: Locale;
  change: (l: Locale) => void;
}) {
  const t = useTranslations();
  return (
    <footer className="wrap">
      <Brand />
      <span>{t("city")}</span>
      {process.env.NEXT_PUBLIC_CONTACT_EMAIL ? (
        <a href={"mailto:" + process.env.NEXT_PUBLIC_CONTACT_EMAIL}>
          {t("contact")}
        </a>
      ) : (
        <Link href="/#wait">
          {t("contact")} · {t("wait")}
        </Link>
      )}
      <Link href="/privacy">{t("privacy")}</Link>
      <select
        value={lang}
        aria-label={t("language")}
        onChange={(e) => change(e.target.value as Locale)}
      >
        {languages.map((l) => (
          <option key={l}>{l}</option>
        ))}
      </select>
    </footer>
  );
}
export default function Shell({ children }: { children: React.ReactNode }) {
  const [lang, set] = useState<Locale>("ru"),
    [query] = useState(
      () =>
        new QueryClient({
          defaultOptions: {
            queries: { retry: 1, refetchOnWindowFocus: false },
          },
        }),
    );
  function change(l: Locale) {
    set(l);
    document.documentElement.lang = l;
    localStorage.setItem("locale", l);
    const url = new URL(location.href);
    url.searchParams.set("lang", l);
    history.replaceState(null, "", url);
  }
  useEffect(() => {
    const l =
      new URL(location.href).searchParams.get("lang") ||
      localStorage.getItem("locale");
    if (languages.includes(l as Locale))
      queueMicrotask(() => change(l as Locale));
  }, []);
  return (
    <NextIntlClientProvider
      locale={lang}
      messages={messages(lang)}
      timeZone="Asia/Almaty"
    >
      <QueryClientProvider client={query}>
        <Navigation lang={lang} change={change} />
        {children}
        <Footer lang={lang} change={change} />
      </QueryClientProvider>
    </NextIntlClientProvider>
  );
}
