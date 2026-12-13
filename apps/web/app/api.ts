import createClient from "openapi-fetch";
import { z } from "zod";
import type { paths, components } from "../schema";
export type Types = components["schemas"];
export type Kind = Types["Result"]["kind"];
export const api = createClient<paths>({});
export function session() {
  const key = "arch.sid";
  let id = localStorage.getItem(key);
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem(key, id);
  }
  return id;
}
export const headers = () => ({ "X-Session-ID": session() });
export const imageUrl = (id: string) =>
  "/api/v1/dataset/image/" + encodeURIComponent(id);
export const ok = z.object({ ok: z.literal(true) });
const point = z.object({
  x: z.number().min(0).max(1),
  y: z.number().min(0).max(1),
});
const geometry = z.object({
  type: z.enum(["box", "point", "line", "ellipse", "polyline"]),
  points: z.array(point).min(1),
  rx: z.number(),
  ry: z.number(),
  rotation: z.number(),
});
export const resultSchema = z
  .object({
    id: z.string(),
    kind: z.string(),
    saved: z.boolean(),
    image_url: z.string().nullable(),
    alignment: z.enum(["perspective", "rotation", "unchanged", "off"]),
    comparison: z
      .object({
        previous_id: z.string(),
        match: z.enum(["registered", "unverified", "recapture"]),
        findings: z
          .array(
            z.object({
              issue_id: z.string(),
              status: z.enum(["improved", "persists", "unclear"]),
              evidence: z.string(),
            }),
          )
          .optional(),
      })
      .nullish(),
    demo: z.boolean(),
    fallback: z.boolean(),
    anchors: z
      .array(
        z.object({
          id: z.string(),
          geometry,
          angle: z.number(),
          support: z.number().min(0).max(1),
        }),
      )
      .optional(),
    bindings: z
      .array(
        z.object({
          issue_id: z.string(),
          anchor_id: z.string(),
          original: geometry,
        }),
      )
      .optional(),
    overall_score: z.number().int().min(0).max(100),
    score_breakdown: z.array(
      z.object({
        criterion: z.string(),
        points: z.number(),
        maximum: z.number(),
      }),
    ),
    issues: z.array(
      z.object({
        id: z.string(),
        severity: z.string(),
        title: z.string(),
        explanation: z.string(),
        annotation: z.object({
          type: z.enum(["box", "point", "line", "ellipse", "polyline"]),
          points: z.array(point).min(1),
          rx: z.number(),
          ry: z.number(),
          rotation: z.number(),
        }),
      }),
    ),
    exercises: z.array(z.object({ task: z.string(), minutes: z.number() })),
    fix_plan: z.array(
      z.object({ order: z.number(), action: z.string(), tool: z.string() }),
    ),
    tool_advice: z.array(z.object({ advice: z.string() })),
    references_used: z.array(z.string()),
    quality_warning: z.string().nullable(),
    disclaimer: z.string(),
  })
  .refine(
    (r) =>
      r.score_breakdown.reduce((s, m) => s + m.points, 0) === r.overall_score,
  );
export async function library() {
  const { data } = await api.GET("/api/v1/dataset/showcase");
  z.array(
    z.object({
      id: z.string(),
      score: z.number(),
      teacher_notes: z.string(),
      kind: z.string(),
    }),
  ).parse(data);
  return data!;
}
export async function getProgress() {
  const { data } = await api.GET("/api/v1/me/progress", {
    params: { header: headers() },
  });
  z.object({
    history: z.array(
      z.object({
        id: z.string(),
        score: z.number(),
        skills: z.record(z.string(), z.number()),
      }),
    ),
    exercises: z.array(z.object({ task: z.string() })),
  }).parse(data);
  return data!;
}
