import { expect, test } from "vitest";
import { basis, project, house } from "../app/house";
import { languages, messages } from "../app/messages";
import { resultSchema } from "../app/api";
test("camera keeps a fixed centre", () => {
  for (const a of [0, 0.4, 0.9])
    expect(project(basis(a), 265, 175, 139)).toEqual([430, 353]);
  expect(house()).not.toMatch(/NaN|undefined/);
});
test("all strings are translated", () => {
  for (const l of languages)
    expect(Object.values(messages(l)).every((s) => !!s?.trim())).toBe(true);
});
test("incomplete analysis rejected", () => {
  expect(resultSchema.safeParse({ overall_score: 200 }).success).toBe(false);
});
