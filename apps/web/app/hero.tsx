"use client";
import Link from "next/link";
import { useEffect, useState, useRef } from "react";
import dynamic from "next/dynamic";
import { ArrowUpRight, ArrowDown, Pause, Play, CirclePlay } from "lucide-react";
import { useTranslations } from "next-intl";
const Camera = dynamic(() => import("./camera"), { ssr: false });
export const kinds = [
  "academic_drawing",
  "technical_drawing",
  "axonometry",
  "composition",
  "model_photo",
] as const;
const paths = [
  "M16 2 3 28h26L16 2ZM3 28q13-7 26 0M16 2v26M8 18h16",
  "M3 28 28 3v25H3ZM14 24l10-10v10H14ZM3 21 21 3M7 17l2 2m2-6 2 2m2-6 2 2",
  "M16 2 3 9v14l13 7 13-7V9L16 2ZM3 9l13 7 13-7M16 16v14M9 6l13 7v14",
  "M3 3h17v17H3zM27 28H9L18 9l9 19ZM29 11a8 8 0 1 1-16 0 8 8 0 0 1 16 0",
  "M2 20l13 7 15-8-13-7L2 20ZM2 24l13 7 15-8M9 16V7l8-4 7 4v9M9 7l7 4 8-4m-8 4v10",
];
export default function Hero({ children }: { children: React.ReactNode }) {
  const t = useTranslations(),
    ref = useRef<HTMLDivElement>(null),
    [drawing, set] = useState<HTMLElement>(),
    [paused, pause] = useState(false);
  useEffect(() => {
    const el = ref.current!,
      media = matchMedia(
        "(min-width: 900px) and (prefers-reduced-motion:no-preference)",
      );
    let shown = false,
      ready = false;
    function sync() {
      set(
        shown &&
          ready &&
          media.matches &&
          navigator.hardwareConcurrency >= 4 &&
          ((navigator as Navigator & { deviceMemory?: number }).deviceMemory ??
            8) >= 4 &&
          document.createElement("canvas").getContext("webgl2")
          ? el
          : undefined,
      );
    }
    const timer = setTimeout(() => {
      ready = true;
      sync();
    }, 3650);
    const observer = new IntersectionObserver(([entry]) => {
      shown = entry.isIntersecting;
      sync();
    });
    observer.observe(el);
    media.addEventListener("change", sync);
    return () => {
      clearTimeout(timer);
      observer.disconnect();
      media.removeEventListener("change", sync);
    };
  }, []);
  return (
    <>
      <section className="hero">
        <div className="wrap sheet">
          <div className="pitch">
            <div className="eyebrow">
              <i />
              {t("tag")}
            </div>
            <h1>
              {t("lead")}
              <br />
              <em>{t("accent")}</em>
            </h1>
            <p>{t("desc")}</p>
            <div className="actions">
              <Link className="btn primary" href="/try">
                {t("check")} <ArrowUpRight size={21} />
              </Link>
              <a className="btn" href="#how">
                <CirclePlay size={19} />
                {t("how")}
              </a>
            </div>
          </div>
          <div ref={ref} className={"drawing " + (paused ? "paused" : "")}>
            {children}
            {drawing && !paused && <Camera drawing={drawing} />}
          </div>
          <div className="legend">
            <a href="#problem">
              <ArrowDown size={17} />
              {t("scroll")}
            </a>
            <div>
              <b>01</b>
              <span>/</span>
              {t("view")}
              <span>М 1:100</span>
              <button
                aria-label={t(paused ? "play" : "pause")}
                onClick={() => pause(!paused)}
              >
                {paused ? <Play size={14} /> : <Pause size={14} />}
              </button>
            </div>
          </div>
          <i className="cross first" />
          <i className="cross last" />
        </div>
      </section>
      <div className="strip">
        <div className="wrap">
          {kinds.map((k, i) => (
            <Link key={k} href={"/try?kind=" + k}>
              <svg
                viewBox="0 0 32 32"
                width="32"
                height="32"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.3"
                strokeLinejoin="round"
              >
                <path d={paths[i]} />
              </svg>
              {t(k)}
            </Link>
          ))}
        </div>
      </div>
    </>
  );
}
