import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import Lenis from "lenis";
gsap.registerPlugin(ScrollTrigger);
export function animate(el: HTMLElement, step: (n: number) => void) {
  const mm = gsap.matchMedia();
  mm.add("(prefers-reduced-motion:no-preference)", () => {
    const lenis = new Lenis({ autoRaf: true, anchors: true, lerp: 0.14 });
    lenis.on("scroll", ScrollTrigger.update);
    gsap.utils.toArray<HTMLElement>("[data-line]", el).forEach((e) =>
      gsap.from(e, {
        opacity: 0,
        y: 12,
        clipPath: "inset(0 0 100% 0)",
        duration: 0.75,
        ease: "power3.out",
        scrollTrigger: { trigger: e, start: "top 94%" },
      }),
    );
    gsap.from(el.querySelectorAll(".growth"), {
      scale: 0.12,
      transformOrigin: "center",
      ease: "power2.out",
      scrollTrigger: {
        trigger: ".radar",
        start: "top 86%",
        end: "center center",
        scrub: 0.6,
      },
    });
    el.querySelectorAll<HTMLElement>("[data-count]").forEach((e) => {
      const v = Number(e.dataset.count);
      gsap.fromTo(
        e,
        { innerText: 0 },
        {
          innerText: v,
          duration: 1.25,
          snap: { innerText: 1 },
          onUpdate() {
            e.innerText = Number(e.innerText.replace(/\s/g, "")).toLocaleString(
              "ru",
            );
          },
          scrollTrigger: { trigger: e },
        },
      );
    });
    if (innerWidth > 800) {
      ScrollTrigger.create({
        trigger: "#how",
        pin: true,
        start: "center center",
        end: "+=145%",
        anticipatePin: 1,
        onUpdate: (self) => step(Math.min(2, Math.floor(self.progress * 3))),
      });
      gsap.to(".study", {
        y: -15,
        scrollTrigger: { trigger: "#how", scrub: 1 },
      });
    }
    const cursor = document.createElement("div");
    cursor.className = "cursor";
    document.body.append(cursor);
    let target: HTMLElement | null = null;
    function move(e: PointerEvent) {
      if (e.pointerType !== "mouse") return;
      const next = (e.target as Element).closest<HTMLElement>(
        ".actions .btn,.tilt",
      );
      if (next !== target && target)
        gsap.to(target, { x: 0, y: 0, rotateX: 0, rotateY: 0, duration: 0.35 });
      target = next;
      gsap.to(cursor, {
        x: e.clientX,
        y: e.clientY,
        opacity: target ? 1 : 0,
        duration: 0.16,
        overwrite: true,
      });
      if (!target) return;
      const r = target.getBoundingClientRect(),
        x = (e.clientX - r.left) / r.width - 0.5,
        y = (e.clientY - r.top) / r.height - 0.5;
      gsap.to(
        target,
        target.classList.contains("tilt")
          ? {
              rotateX: -y * 5,
              rotateY: x * 6,
              transformPerspective: 800,
              duration: 0.24,
              overwrite: true,
            }
          : { x: x * 9, y: y * 8, duration: 0.22, overwrite: true },
      );
    }
    document.addEventListener("pointermove", move);
    return () => {
      lenis.destroy();
      cursor.remove();
      document.removeEventListener("pointermove", move);
    };
  });
  return () => mm.revert();
}
