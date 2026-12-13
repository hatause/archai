"use client";
import { useState, useEffect } from "react";
import { useTranslations } from "next-intl";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { z } from "zod";
import { api, Types, Kind, ok, imageUrl } from "../api";
import { kinds } from "../hero";

type C = Types["Candidate"];
const auth = (token: string) => ({ Authorization: "Bearer " + token });
function Preview({ c, token }: { c: C; token: string }) {
  const t = useTranslations();
  const { data } = useQuery({
    queryKey: ["preview", c.id],
    enabled: !!c.local,
    gcTime: 0,
    queryFn: async () => {
      const res = await fetch("/api/v1/admin/candidates/" + c.id + "/preview", {
        headers: auth(token),
      });
      if (!res.ok) throw Error();
      return URL.createObjectURL(await res.blob());
    },
  });
  useEffect(
    () => () => {
      if (data) URL.revokeObjectURL(data);
    },
    [data],
  );
  const url = c.local ? data : c.thumbnail;
  return (
    <div className="space-y-4">
      {url &&
        (c.local.endsWith(".pdf") ? (
          <a target="_blank" rel="noreferrer" href={url}>
            {t("open")} PDF ↗
          </a>
        ) : (
          <img
            className="max-h-96 object-contain"
            referrerPolicy="no-referrer"
            loading="lazy"
            alt={c.title}
            src={url}
          />
        ))}
      <h3>{c.title}</h3>
      <p>
        {c.author} · {Math.round(c.confidence * 100)}%
      </p>
      <p>{c.license || t("unknown")}</p>
      {c.local ? (
        <small>{c.local}</small>
      ) : (
        <a href={c.source_url} target="_blank" rel="noreferrer">
          {t("source")} ↗
        </a>
      )}
      {c.status === "permission" && <p className="tag">{t("permission")}</p>}
    </div>
  );
}
function Editor({ c, token }: { c: C; token: string }) {
  const t = useTranslations(),
    q = useQueryClient();
  const [license, set] = useState(""),
    [consent, allow] = useState(false),
    [file, pick] = useState<File>();
  const edit = useMutation({
    mutationFn: async (cmd: "permission" | "reject" | FormData) => {
      const params = { path: { id: c.id! } },
        headers = auth(token);
      const response =
        typeof cmd === "string"
          ? await api.POST(
              cmd === "reject"
                ? "/api/v1/admin/candidates/{id}/reject"
                : "/api/v1/admin/candidates/{id}/permission",
              { params, headers },
            )
          : await api.POST("/api/v1/admin/candidates/{id}/approve", {
              params,
              headers,
              body: {
                kind: cmd.get("kind") as Kind,
                score: Number(cmd.get("score")),
                teacher_notes: String(cmd.get("notes")),
                license,
                consent,
              },
              bodySerializer: (body) => {
                const out = new FormData();
                Object.entries(body).forEach(([k, v]) =>
                  out.append(k, String(v)),
                );
                if (file) out.append("image", file);
                return out;
              },
            });
      if (!response.data)
        throw Error(String(response.error?.detail || t("failure")));
      return response.data;
    },
    onSuccess: () => q.invalidateQueries(),
  });
  return (
    <article className="panel pair editor">
      <Preview token={token} c={c} />
      <form
        className="fields"
        onSubmit={(e) => {
          e.preventDefault();
          edit.mutate(new FormData(e.currentTarget));
        }}
      >
        <select defaultValue={c.kind} name="kind" aria-label={t("kind")}>
          {kinds.map((k) => (
            <option key={k} value={k}>
              {t(k)}
            </option>
          ))}
        </select>
        <select name="score" aria-label={t("score")}>
          {[100, 80, 50].map((n) => (
            <option key={n}>{n}</option>
          ))}
        </select>
        <textarea
          required
          minLength={3}
          name="notes"
          placeholder={t("notes")}
          aria-label={t("notes")}
        />
        <select
          value={license}
          onChange={(e) => set(e.target.value)}
          aria-label={t("license")}
        >
          <option value="">{t("license")}</option>
          {["CC0", "CC BY", "CC BY-SA", "Public Domain"].map((l) => (
            <option key={l}>{l}</option>
          ))}
        </select>
        <label>
          <input
            type="checkbox"
            checked={consent}
            onChange={(e) => allow(e.target.checked)}
          />{" "}
          {t("consent")}
        </label>
        {!c.local.endsWith(".jpg") && (
          <input
            type="file"
            required
            aria-label={t("choose")}
            onChange={(e) => pick(e.target.files?.[0])}
          />
        )}
        <button
          className="btn primary"
          disabled={(!license && !consent) || edit.isPending}
        >
          {t("approve")}
        </button>
        <div className="row">
          <button
            type="button"
            disabled={edit.isPending || c.status === "permission"}
            onClick={() => edit.mutate("permission")}
          >
            {t("permission")}
          </button>
          <button
            type="button"
            disabled={edit.isPending}
            onClick={() => edit.mutate("reject")}
          >
            {t("reject")}
          </button>
        </div>
        {edit.isError && <p role="alert">{edit.error.message}</p>}
      </form>
    </article>
  );
}
function Dashboard({ token }: { token: string }) {
  const t = useTranslations(),
    q = useQueryClient(),
    headers = auth(token);
  const candidates = useQuery({
    queryKey: ["admin", "candidates"],
    queryFn: async () => {
      const { data } = await api.GET("/api/v1/admin/candidates", { headers });
      z.array(
        z.object({ id: z.string(), title: z.string(), status: z.string() }),
      ).parse(data);
      return data!.filter((c) => ["pending", "permission"].includes(c.status));
    },
  });
  const items = useQuery({
    queryKey: ["admin", "items"],
    queryFn: async () => {
      const { data } = await api.GET("/api/v1/admin/dataset/items", {
        headers,
      });
      z.array(z.object({ id: z.string(), score: z.number() })).parse(data);
      return data!;
    },
  });
  const refresh = useMutation({
    mutationFn: async () =>
      z
        .object({
          total: z.number(),
          updated: z.number(),
          skipped: z.array(z.string()),
        })
        .parse(
          (await api.POST("/api/v1/admin/dataset/reindex", { headers })).data,
        ),
    onSuccess: () => q.invalidateQueries(),
  });
  return (
    <div className="space-y-7">
      <div className="row">
        <a href="#collection">
          {t("library")} ({items.data?.length}) ↓
        </a>
        <button
          className="btn"
          onClick={() => refresh.mutate()}
          disabled={refresh.isPending}
        >
          {t("reindex")}
        </button>
      </div>
      {refresh.data && (
        <p role="status">
          {t("done")} · {refresh.data.updated} / {refresh.data.total}{" "}
          {refresh.data.skipped.join(", ")}
        </p>
      )}
      {(candidates.isError || refresh.isError || items.isError) && (
        <p role="alert">{t("failure")}</p>
      )}
      <h2>{t("candidates")}</h2>
      {candidates.data?.length === 0 && <p>{t("none")}</p>}
      {candidates.data?.map((c) => (
        <Editor key={c.id} token={token} c={c} />
      ))}
      <h2 id="collection">{t("library")}</h2>
      <div className="trio">
        {items.data?.map((m) => (
          <article key={m.id} className="panel">
            <img src={imageUrl(m.id)} alt={t(m.kind)} loading="lazy" />
            <b>
              {t(m.kind)} · {m.score}
            </b>
            <small>
              {m.id} · {m.license || t("consent")}
            </small>
            <p>{m.teacher_notes}</p>
          </article>
        ))}
      </div>
    </div>
  );
}
export default function Admin() {
  const t = useTranslations(),
    q = useQueryClient(),
    [token, set] = useState("");
  const login = useMutation({
    mutationFn: async (v: string) => {
      ok.parse(
        (await api.POST("/api/v1/admin/login", { headers: auth(v) })).data,
      );
      set(v);
    },
  });
  return (
    <main className="page wrap">
      <div className="row">
        <h1>{t("moderation")}</h1>
        {token && (
          <button
            onClick={() => {
              set("");
              q.removeQueries({ queryKey: ["admin"] });
              login.reset();
            }}
          >
            {t("logout")}
          </button>
        )}
      </div>
      {token ? (
        <Dashboard token={token} />
      ) : (
        <form
          className="fields max-w-md"
          onSubmit={(e) => {
            e.preventDefault();
            login.mutate(String(new FormData(e.currentTarget).get("token")));
          }}
        >
          <input
            type="password"
            autoComplete="off"
            required
            aria-label={t("token")}
            placeholder={t("token")}
            name="token"
          />
          <button className="btn primary">{t("login")}</button>
          {login.isError && <p role="alert">{t("failure")}</p>}
        </form>
      )}
    </main>
  );
}
