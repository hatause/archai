"use client";
import { useEffect, useState, useRef } from "react";
import { useTranslations } from "next-intl";
import { useMutation, useQuery } from "@tanstack/react-query";
import { ArrowUpRight, Check } from "lucide-react";
import { motion, useReducedMotion } from "framer-motion";
import Link from "next/link";
import dynamic from "next/dynamic";
import { api, library, imageUrl, ok, Types } from "./api";
import { Radar } from "./radar";
const Workspace = dynamic(() => import("./workspace"), { ssr: false });
function Wait() {
  const t = useTranslations(),
    reduce = useReducedMotion();
  const request = useMutation({
    mutationFn: async (body: Types["Entry"]) =>
      ok.parse((await api.POST("/api/v1/waitlist", { body })).data),
  });
  return (
    <section id="wait" className="blockSection">
      <h2 data-line>
        {t("wait")}
        <em>.</em>
      </h2>
      {request.isSuccess ? (
        <motion.p
          role="status"
          initial={reduce ? false : { opacity: 0 }}
          animate={{ opacity: 1 }}
          className="flex gap-3"
        >
          <Check />
          {t("thanks")}
        </motion.p>
      ) : (
        <form
          className="signup"
          onSubmit={(e) => {
            e.preventDefault();
            const d = new FormData(e.currentTarget);
            request.mutate({
              email: String(d.get("email")),
              role: d.get("role") as Types["Entry"]["role"],
            });
          }}
        >
          <input
            type="email"
            required
            name="email"
            placeholder="Email"
            aria-label="Email"
          />
          <select name="role" aria-label={t("role")}>
            {["applicant", "student", "teacher", "bureau"].map((k) => (
              <option key={k} value={k}>
                {t(k)}
              </option>
            ))}
          </select>
          <button disabled={request.isPending} className="btn primary">
            {t("join")}
            <ArrowUpRight size={19} />
          </button>
          {request.isError && <p role="alert">{t("failure")}</p>}
        </form>
      )}
    </section>
  );
}
function Walk({ step, set }: { step: number; set: (s: number) => void }) {
  const t = useTranslations();
  return (
    <section id="how" className="blockSection pair">
      <div>
        <h2 className="micro">02 / {t("how")}</h2>
        {[0, 1, 2].map((i) => (
          <button
            key={i}
            aria-pressed={step === i}
            className={"walk " + (step === i ? "active" : "")}
            onClick={() => set(i)}
          >
            <span>0{i + 1}</span>
            {t("s" + (i + 1))}
          </button>
        ))}
        <p>{t("p" + (step + 1))}</p>
      </div>
      <div className="study">
        {step === 2 ? (
          <ol className="plan">
            {t("p3")
              .split(". ")
              .map((s, i) => (
                <li key={s}>
                  <em>0{i + 1}</em> {s}
                </li>
              ))}
          </ol>
        ) : (
          <>
            <img
              width={1100}
              height={820}
              src={imageUrl("study-0-80") + "?thumb=true"}
              alt={t("academic_drawing")}
              loading="lazy"
            />
            {step === 1 && (
              <>
                <svg viewBox="0 0 1100 820" aria-hidden>
                  {[
                    "M210 260L425 370 800 195",
                    "M213 234v300h205",
                    "M588 540a125 125 0 1 0 250 0a125 125 0 1 0 -250 0",
                  ].map((d, i) => (
                    <path
                      key={i}
                      className="stroke"
                      d={d}
                      pathLength={1}
                      style={{ animationDelay: i * 0.45 + "s" }}
                    />
                  ))}
                </svg>
                {["perspective", "proportions", "tone"].map((k, i) => (
                  <span
                    key={k}
                    style={{
                      left: [38, 9, 59][i] + "%",
                      top: [31, 60, 68][i] + "%",
                      animationDelay: i * 0.45 + "s",
                    }}
                  >
                    {t(k)}
                  </span>
                ))}
              </>
            )}
          </>
        )}
      </div>
    </section>
  );
}
export default function Landing() {
  const t = useTranslations(),
    root = useRef<HTMLDivElement>(null),
    [step, set] = useState(0),
    [visible, show] = useState(false);
  const { data = [], isError } = useQuery({
    queryKey: ["library"],
    queryFn: library,
  });
  useEffect(() => {
    let cleanup: (() => void) | undefined,
      live = true;
    const observer = new IntersectionObserver(
      ([e]) => {
        if (e.isIntersecting) {
          show(true);
          observer.disconnect();
        }
      },
      { rootMargin: "600px" },
    );
    observer.observe(document.getElementById("live")!);
    if (!matchMedia("(prefers-reduced-motion:reduce)").matches)
      import("./motion").then((m) => {
        if (live && root.current) cleanup = m.animate(root.current, set);
      });
    return () => {
      live = false;
      cleanup?.();
      observer.disconnect();
    };
  }, []);
  return (
    <div className="wrap" ref={root}>
      <section className="blockSection" id="problem">
        <h2 className="micro">01 / {t("problem")}</h2>
        <div className="trio">
          {[
            t("q"),
            <>
              <span data-count="3000">3 000</span>–
              <span data-count="7000">7 000</span> ₸
            </>,
            "ChatGPT",
          ].map((title, i) => (
            <article key={i}>
              <h3 data-line>{title}</h3>
              <p data-line>{t("q" + (i + 1))}</p>
            </article>
          ))}
        </div>
      </section>
      <Walk step={step} set={set} />
      <section className="blockSection" id="live">
        <div className="micro">03 / {t("example")}</div>
        <h2 data-line>{t("live")}</h2>
        {visible && <Workspace compact />}
      </section>
      <section className="blockSection" id="refs">
        <div className="micro">04 / {t("refs")}</div>
        <h2 data-line>{t("library")}</h2>
        <p>{t("ethics")}</p>
        {isError && <p role="alert">{t("failure")}</p>}
        <div className="trio">
          {[100, 80, 50].map((level, i) => {
            const matches = data.filter((r) => r.score === level),
              m =
                matches.find((r) => !r.placeholder) ||
                matches.find(
                  (r) =>
                    r.kind ===
                    ["axonometry", "academic_drawing", "composition"][i],
                ) ||
                matches[0];
            return (
              m && (
                <figure key={level} className="reference tilt" tabIndex={0}>
                  <img
                    width={610}
                    height={455}
                    loading="lazy"
                    src={imageUrl(m.id) + "?thumb=true"}
                    alt={t(m.kind)}
                  />
                  <figcaption>
                    <b>{level} / 100</b>
                    {m.placeholder ? t("example") : m.author}
                    <p>{m.placeholder ? t("note" + level) : m.teacher_notes}</p>
                  </figcaption>
                </figure>
              )
            );
          })}
        </div>
      </section>
      <section className="blockSection pair">
        <div>
          <div className="micro">05 / {t("example")}</div>
          <h2 data-line>{t("trajectory")}</h2>
          <h3>{t("weak")}</h3>
          <p>{t("practice")}</p>
          <Link className="btn" href="/progress">
            {t("progress")}
            <ArrowUpRight />
          </Link>
        </div>
        <Radar values={[88, 73, 42, 82, 67, 96]} />
      </section>
      <section className="blockSection" id="pricing">
        <div className="micro">06 / {t("wait")}</div>
        <h2 data-line>{t("pricing")}</h2>
        <div className="trio">
          {["free", "monthly", "intense"].map((k, i) => (
            <article
              className={"panel tilt " + (i === 1 ? "highlight" : "")}
              key={k}
            >
              <h3>{t(k)}</h3>
              <strong>
                {["0 ₸", "4 900 ₸", "24 900 ₸"][i]}
                {i === 1 && <small> / {t("month")}</small>}
              </strong>
              <p>{t(["freeBody", "unlimited", "intenseBody"][i])}</p>
              <Link
                className={"btn " + (i === 1 ? "primary" : "")}
                href={i ? "/#wait" : "/try"}
              >
                {t(i ? "join" : "start")}
                <ArrowUpRight size={18} />
              </Link>
            </article>
          ))}
        </div>
        {["studio", "universities"].map((k, i) => (
          <a href="#wait" className="price" key={k}>
            {t(k)}
            <span>
              {i ? "150 000–300 000" : t("from") + " 25 000"} ₸ / {t("month")}
            </span>
            <ArrowUpRight />
          </a>
        ))}
      </section>
      <section className="blockSection pair" id="partners">
        {["teacher", "bureaus"].map((k, i) => (
          <Link key={k} href={"/" + k} className="panel tilt">
            <div className="micro">
              0{7 + i} / {t("example")}
            </div>
            <h3>
              {t(i ? "offices" : "universities")} <ArrowUpRight />
            </h3>
            <p>{t(i ? "bureauBody" : "teacherBody")}</p>
          </Link>
        ))}
      </section>
      <Wait />
    </div>
  );
}
