"use client";
import { Canvas, useFrame } from "@react-three/fiber";
import { OrthographicCamera } from "@react-three/drei";
import { Vector3 } from "three";
import { useEffect, useMemo, useRef } from "react";
import { matrix, project, type Basis } from "./house";
function Rig({ drawing }: { drawing: HTMLElement }) {
  const faces = useMemo(
    () =>
      Array.from(
        drawing.querySelectorAll<SVGElement>("[data-plane],[data-pin]"),
        (el) => ({
          el,
          pin: !!el.dataset.pin,
          p: (el.dataset.pin || el.dataset.plane || "").split(" ").map(Number),
        }),
      ),
    [drawing],
  );
  const position = useRef([0.668, 0.426]);
  const cursor = useRef({ x: 0, y: 0 });
  useEffect(() => {
    function update(e: PointerEvent) {
      cursor.current.x = Math.max(
        -1,
        Math.min(1, (e.clientX / innerWidth) * 2 - 1),
      );
      cursor.current.y = Math.max(
        -1,
        Math.min(1, 1 - (e.clientY / innerHeight) * 2),
      );
    }
    window.addEventListener("pointermove", update);
    return () => window.removeEventListener("pointermove", update);
  }, []);
  useFrame(({ camera, clock }, delta) => {
    const pointer = cursor.current;
    const v = position.current,
      s = clock.elapsedTime,
      d = 1 - Math.exp(-3 * Math.min(delta, 0.05));
    v[0] += (0.668 + pointer.x * 0.117 + Math.sin(s * 0.32) * 0.036 - v[0]) * d;
    v[1] += (0.426 + pointer.y * 0.056 - v[1]) * d;
    const [a, e] = v;
    camera.position
      .set(Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e))
      .multiplyScalar(1800);
    camera.lookAt(0, 0, 0);
    camera.updateMatrixWorld();
    const b = [
      new Vector3(1, 0, 0),
      new Vector3(0, 0, 1),
      new Vector3(0, 1, 0),
    ].map((p) => {
      p.transformDirection(camera.matrixWorldInverse);
      return [p.x, -p.y];
    }) as Basis;
    for (const { el, pin, p } of faces)
      el.setAttribute(
        "transform",
        pin
          ? "translate(" +
              project(b, p[0], p[1], p[2]).join(" ") +
              ") rotate(" +
              p[3] +
              ")"
          : matrix(b, p[0], p[1]),
      );
  });
  return <OrthographicCamera makeDefault far={3000} />;
}
export default function Camera({ drawing }: { drawing: HTMLElement }) {
  return (
    <div className="camera">
      <Canvas dpr={1} gl={{ antialias: false, alpha: true }}>
        <Rig drawing={drawing} />
      </Canvas>
    </div>
  );
}
