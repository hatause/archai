"use client";
import { useState } from "react";
import Link from "next/link";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useTranslations } from "next-intl";
import { ArrowUpRight, Users, LogOut } from "lucide-react";
import { z } from "zod";
import { api, Types, ok, Kind } from "../api";
import { kinds } from "../hero";
const headers = { "X-Arch-Client": "web" };
const profile = z
  .object({
    email: z.string(),
    role: z.enum(["student", "teacher"]),
    groups: z.array(
      z.object({
        code: z.string(),
        name: z.string(),
        kind: z.string(),
        paired: z.number(),
        mean_delta: z.number().nullable(),
        records: z.array(
          z.object({
            alias: z.string(),
            count: z.number(),
            before: z.number().nullable(),
            after: z.number().nullable(),
          }),
        ),
      }),
    ),
  })
  .nullable();
async function me() {
  const { data, response } = await api.GET("/api/v1/account/me", {
    cache: "no-store",
  });
  if (!response.ok) throw Error();
  profile.parse(data);
  return data ?? null;
}
function check(response: Response, data: unknown) {
  if (!response.ok) throw Error(String(response.status));
  ok.parse(data);
}
function Access() {
  const t = useTranslations(),
    [signup, toggle] = useState(false),
    query = useQueryClient();
  const mutation = useMutation({
    mutationFn: async (d: FormData) => {
      const body = {
        email: String(d.get("email")),
        password: String(d.get("password")),
      };
      const { response, data } = signup
        ? await api.POST("/api/v1/account/register", {
            headers,
            body: { ...body, role: d.get("role") as Types["SignUp"]["role"] },
          })
        : await api.POST("/api/v1/account/login", { headers, body });
      check(response, data);
    },
    onSuccess: () => {
      query.clear();
      window.location.replace("/account");
    },
  });
  return (
    <div className="pair align">
      <div>
        <div className="micro">ArchMentor AI / ID</div>
        <h1>{t("account")}</h1>
        <p>{t("guestHistory")}</p>
        <Link className="btn" href="/try">
          {t("check")}
          <ArrowUpRight size={18} />
        </Link>
      </div>
      <form
        className="panel fields"
        onSubmit={(e) => {
          e.preventDefault();
          mutation.mutate(new FormData(e.currentTarget));
        }}
      >
        <div className="options">
          {[false, true].map((b) => (
            <button
              type="button"
              key={String(b)}
              aria-pressed={signup === b}
              onClick={() => {
                toggle(b);
                mutation.reset();
              }}
            >
              {t(b ? "register" : "login")}
            </button>
          ))}
        </div>
        <label>
          Email
          <input
            autoComplete="email"
            type="email"
            name="email"
            required
            maxLength={254}
          />
        </label>
        <label>
          {t("pass")}
          <input
            type="password"
            minLength={12}
            maxLength={128}
            required
            name="password"
            placeholder={t("passHint")}
            autoComplete={signup ? "new-password" : "current-password"}
          />
        </label>
        {signup && (
          <label>
            {t("role")}
            <select name="role">
              <option value="student">{t("student")}</option>
              <option value="teacher">{t("teacher")}</option>
            </select>
          </label>
        )}
        <button disabled={mutation.isPending} className="btn primary">
          {t(signup ? "register" : "login")}
          <ArrowUpRight size={18} />
        </button>
        {mutation.isError && (
          <small role="alert">
            {t(
              mutation.error.message === "409"
                ? "inUse"
                : mutation.error.message === "401"
                  ? "badCredentials"
                  : "failure",
            )}
          </small>
        )}
        <Link href="/privacy">
          <small>{t("privacy")} ↗</small>
        </Link>
      </form>
    </div>
  );
}
function Dashboard({ person }: { person: Types["Profile"] }) {
  const t = useTranslations(),
    query = useQueryClient(),
    teacher = person.role === "teacher";
  const mutate = useMutation({
    mutationFn: async (cmd: FormData | string) => {
      if (cmd === "logout") {
        const { response, data } = await api.POST("/api/v1/account/logout", {
          headers,
        });
        check(response, data);
        query.clear();
        window.location.replace("/account");
        return;
      }
      const { response, data } =
        typeof cmd === "string"
          ? await api.POST("/api/v1/account/groups/{code}/leave", {
              headers,
              params: { path: { code: cmd } },
            })
          : teacher
            ? await api.POST("/api/v1/account/groups", {
                headers,
                body: {
                  name: String(cmd.get("name")),
                  kind: cmd.get("kind") as Kind,
                },
              })
            : await api.POST("/api/v1/account/join", {
                headers,
                body: { code: String(cmd.get("code")).trim(), consent: true },
              });
      check(response, data);
      await query.invalidateQueries({ queryKey: ["account"] });
    },
  });
  return (
    <>
      <div className="row">
        <div>
          <div className="micro">
            {t(person.role)} / {person.email}
          </div>
          <h1>{t("account")}</h1>
        </div>
        <button
          className="btn"
          disabled={mutate.isPending}
          onClick={() => mutate.mutate("logout")}
        >
          <LogOut size={16} />
          {t("logout")}
        </button>
      </div>
      <div className="actions mb-12">
        <Link href="/try" className="btn primary">
          {t("check")} ↗
        </Link>
        <Link href="/progress" className="btn">
          {t("progress")} ↗
        </Link>
      </div>
      <section className="pair align">
        <div>
          <h2>{t("pilot")}</h2>
          <p>{t("pilotHelp")}</p>
          <p className="my-4">{t(teacher ? "sendCode" : "pilotNotice")}</p>
          <small>{t("pilotCaveat")}</small>
        </div>
        <form
          className="fields panel"
          onSubmit={(e) => {
            e.preventDefault();
            const form = e.currentTarget;
            mutate.mutate(new FormData(form), {
              onSuccess: () => form.reset(),
            });
          }}
        >
          {teacher ? (
            <>
              <label>
                {t("groupName")}
                <input name="name" minLength={2} maxLength={60} required />
              </label>
              <label>
                {t("kind")}
                <select name="kind">
                  {kinds.map((k) => (
                    <option key={k} value={k}>
                      {t(k)}
                    </option>
                  ))}
                </select>
              </label>
            </>
          ) : (
            <>
              <label>
                {t("code")}
                <input
                  required
                  name="code"
                  autoComplete="off"
                  minLength={8}
                  maxLength={20}
                />
              </label>
              <label className="consent">
                <input type="checkbox" required />
                {t("permit")}
              </label>
            </>
          )}
          <button disabled={mutate.isPending} className="btn primary">
            <Users size={17} />
            {t(teacher ? "createGroup" : "enroll")}
          </button>
          {mutate.isError && (
            <small role="alert">
              {t(
                ["404", "409"].includes(mutate.error.message)
                  ? "badCode"
                  : "failure",
              )}
            </small>
          )}
        </form>
      </section>
      {person.groups.map((g) => (
        <article key={g.code} className="panel cohort mt-8">
          <div className="row">
            <div>
              <div className="micro">{t(g.kind)}</div>
              <h3>{g.name}</h3>
            </div>
            {teacher ? (
              <div>
                {t("code")} <code>{g.code}</code>
              </div>
            ) : (
              <button
                className="btn"
                disabled={mutate.isPending}
                onClick={() => mutate.mutate(g.code)}
              >
                {t("leave")}
              </button>
            )}
          </div>
          {g.paired ? (
            <p>
              {t("paired")} {g.paired} · {t("mean")}{" "}
              <em>
                {(g.mean_delta ?? 0) > 0 ? "+" : ""}
                {g.mean_delta}
              </em>
            </p>
          ) : (
            <p>{t("noPairs")}</p>
          )}
          {!!g.records.length && (
            <table>
              <thead>
                <tr>
                  {["participant", "works", "before", "after"].map((l) => (
                    <th key={l}>{t(l)}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {g.records.map((row) => (
                  <tr key={row.alias}>
                    <td>{row.alias}</td>
                    <td>{row.count}</td>
                    <td>{row.before ?? "—"}</td>
                    <td>{row.after ?? "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </article>
      ))}
    </>
  );
}
export default function Account() {
  const t = useTranslations();
  const { data, isPending, isError } = useQuery({
    queryKey: ["account"],
    queryFn: me,
    refetchOnWindowFocus: true,
  });
  return (
    <main className="wrap page account">
      {isPending ? (
        "…"
      ) : isError ? (
        <p role="alert">{t("failure")}</p>
      ) : data ? (
        <Dashboard person={data} />
      ) : (
        <Access />
      )}
    </main>
  );
}
