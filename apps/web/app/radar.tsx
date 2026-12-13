"use client";
import { useTranslations } from "next-intl";
export const axes = [
  "perspective",
  "tone",
  "ellipses",
  "axonometry",
  "section_drawing",
  "composition",
];
export function Radar({ values }: { values: number[] }) {
  const t = useTranslations();
  const points = (v: number, i: number) =>
    [
      240 + Math.sin((i * Math.PI) / 3) * v,
      180 - Math.cos((i * Math.PI) / 3) * v,
    ].map((n) => Math.round(n * 100) / 100);
  const shape = (values: number[]) =>
    values.map((v, i) => points(v, i).join(",")).join(" ");
  return (
    <svg
      className="radar"
      viewBox="0 0 480 360"
      role="img"
      aria-label={axes.map((k, i) => t(k) + " " + values[i]).join(", ")}
    >
      {Array.from({ length: 5 }, (_, i) => (
        <polygon
          key={i}
          points={shape(axes.map(() => 26 * (i + 1)))}
          fill="none"
          stroke="#ffffff36"
        />
      ))}
      {axes.map((k, i) => {
        const [x, y] = points(150, i);
        return (
          <g key={k}>
            <path
              d={"M240 180L" + points(130, i).join(" ")}
              stroke="#ffffff35"
            />
            <text x={x} y={y} textAnchor="middle" fill="#d9d9d6" fontSize="13">
              {t(k)}
            </text>
            <text
              x={x}
              y={y + 17}
              textAnchor="middle"
              fill="var(--hot)"
              fontSize="14"
            >
              {values[i] || "—"}
            </text>
          </g>
        );
      })}
      <polygon
        className="growth"
        points={shape(values.map((v) => v * 1.3))}
        fill="#ff69333d"
        stroke="var(--hot)"
        strokeWidth="2"
      />
    </svg>
  );
}
