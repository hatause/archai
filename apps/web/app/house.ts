// Orthographic plates. The same 3D bases drive the SVG print and the live camera.
export type Axis = [number, number];
export type Basis = [Axis, Axis, Axis];
export function basis(a = 0.668, e = 0.426): Basis {
  return [
    [Math.cos(a), Math.sin(a) * Math.sin(e)],
    [-Math.sin(a), Math.cos(a) * Math.sin(e)],
    [0, -Math.cos(e)],
  ];
}
export function project(
  [u, v, h]: Basis,
  x: number,
  z: number,
  y: number,
): Axis {
  return [
    430 + (x - 265) * u[0] + (z - 175) * v[0] + (y - 139) * h[0],
    353 + (x - 265) * u[1] + (z - 175) * v[1] + (y - 139) * h[1],
  ];
}
export function matrix(b: Basis, f: number, w: number) {
  const [u, v, h] = b;
  const [x, y] = project(b, f === 2 ? w : 0, f === 1 ? w : 0, f === 0 ? w : 0);
  const a = f === 2 ? v : u,
    c = f === 0 ? v : h;
  return "matrix(" + [...a, ...c, x, y].join(" ") + ")";
}
export function house() {
  let out = "",
    stage = 0,
    n = 0,
    seed = 19;
  const rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const edge = "#e1e3dc",
    mid = "#979e9f",
    dim = "#697176",
    ink = "#15191c",
    hot = "#ff652e";
  const plane = (f: number, w: number, body: string) => {
    out +=
      '<g data-plane="' +
      f +
      " " +
      w +
      '" transform="' +
      matrix(basis(), f, w) +
      '" style="--delay:' +
      ([0, 0.5, 1.04, 1.58, 2.05, 2.42][stage] + (n++ % 13) * 0.023).toFixed(
        2,
      ) +
      's">' +
      body +
      "</g>";
  };
  const line = (a: number, b: number, c: number, d: number) =>
    "M" + a + " " + b + "L" + c + " " + d;
  const path = (
    d: string,
    color = edge,
    width = 0.95,
    fill = "none",
    dash = false,
  ) =>
    '<path d="' +
    d +
    '" fill="' +
    fill +
    '" stroke="' +
    color +
    '" stroke-width="' +
    width +
    '" vector-effect="non-scaling-stroke" ' +
    (dash ? 'stroke-dasharray="5 5"' : 'pathLength="1" class="pen"') +
    "/>";
  const rect = (
    a: number,
    b: number,
    w: number,
    h: number,
    c = ink,
    s = edge,
    t = 1,
  ) => path("M" + a + " " + b + "h" + w + "v" + h + "h-" + w + "Z", s, t, c);
  function repeat(count: number, fn: (i: number) => string) {
    return Array.from({ length: count }, (_, i) => fn(i)).join("");
  }
  const slab = (
    x: number,
    z: number,
    y: number,
    w: number,
    l: number,
    h: number,
    cl = "#24292c",
    cr = "#303638",
    ct = "#292f32",
  ) => {
    plane(
      1,
      z + l,
      rect(x, y, w, h, cl) + path(line(x, y + 3, x + w, y + 3), mid, 0.5),
    );
    plane(
      2,
      x + w,
      rect(z, y, l, h, cr) + path(line(z, y + 3, z + l, y + 3), mid, 0.55),
    );
    plane(0, y + h, rect(x, z, w, l, ct));
  };
  function glass(
    f: number,
    d: number,
    x: number,
    y: number,
    w: number,
    h: number,
    num: number,
  ) {
    let a = rect(x, y, w, h, "#101518");
    const size = w / num;
    for (let i = 0; i < num; i++) {
      const p = x + i * size;
      a += rect(p + 2, y + 3, size - 4, h - 6, "none", mid, 0.65);
      a += path(
        line(p + 6, y + 4, p + 6, y + h - 4) +
          line(p + 8, y + 4, p + 8, y + h - 4),
        "#71797e",
        0.55,
      );
      a += path(
        repeat(6, (j) =>
          line(p + 9, y + 9 + j * 5, p + size - 4, y + size - 4 + j * 5),
        ),
        "#475057",
        0.45,
      );
    }
    a += path(
      line(x, y + h - 15, x + w, y + h - 15) + line(x, y + 12, x + w, y + 12),
      mid,
      0.6,
    );
    plane(f, d, a);
  }
  function screen(
    f: number,
    d: number,
    x: number,
    y: number,
    w: number,
    h: number,
    gap = 5,
  ) {
    plane(
      f,
      d,
      rect(x, y, w, h, "#14191b") +
        path(
          repeat(Math.floor(w / gap), (i) =>
            line(x + i * gap, y, x + i * gap, y + h),
          ),
          edge,
          0.85,
        ) +
        path(
          repeat(Math.floor(w / gap), (i) =>
            line(x + 1.6 + i * gap, y, x + 1.6 + i * gap, y + h),
          ),
          dim,
          0.6,
        ),
    );
  }
  function concrete(
    f: number,
    d: number,
    x: number,
    y: number,
    w: number,
    h: number,
  ) {
    plane(
      f,
      d,
      rect(x, y, w, h, "#353a3c") +
        path(
          repeat(Math.floor((w * h) / 65), () => {
            const u = ~~(rand() * w) + x,
              v = ~~(rand() * h) + y;
            return line(u, v, u + 1, v + 1);
          }),
          mid,
          0.57,
        ) +
        path(
          repeat(Math.floor(w / 40), (i) =>
            line(x + i * 40, y, x + i * 40, y + h),
          ) +
            repeat(Math.floor(h / 40), (i) =>
              line(x, y + i * 40, x + w, y + i * 40),
            ),
          mid,
          0.55,
        ),
    );
  }
  function rail(f: number, d: number, x: number, y: number, w: number) {
    plane(
      f,
      d,
      path(line(x, y + 36, x + w, y + 36) + line(x, y + 33, x + w, y + 33)) +
        path(
          repeat(Math.floor(w / 7) + 1, (i) =>
            line(x + i * 7, y, x + i * 7, y + 33),
          ),
          mid,
          0.75,
        ),
    );
  }
  // Setting-out axes, extension lines and roof projections
  plane(
    0,
    0,
    path(
      [-10, 60, 265, 480, 540].map((i) => line(i, -160, i, 536)).join("") +
        [-5, 80, 180, 310, 360].map((j) => line(-145, j, 680, j)).join(""),
      dim,
      0.6,
      "none",
      true,
    ),
  );
  for (const x of [0, 530])
    plane(
      2,
      x,
      path(
        [0, 350].map((z) => line(z, -48, z, 415)).join(""),
        dim,
        0.7,
        "none",
        true,
      ),
    );
  plane(
    0,
    276,
    path(
      line(-70, 0, 610, 0) +
        line(0, -115, 0, 440) +
        line(-75, 350, 610, 350) +
        line(530, -100, 530, 451),
      dim,
      0.65,
    ),
  );
  plane(
    0,
    0,
    path(
      line(-20, 423, 559, 423) +
        line(596, -10, 596, 366) +
        line(0, 360, 0, 449) +
        line(530, 360, 530, 449) +
        line(545, 0, 619, 0) +
        line(545, 350, 619, 350),
      mid,
      0.83,
    ) +
      path(
        [0, 265, 530].map((x) => line(x - 7, 416, x + 7, 430)).join("") +
          [0, 175, 350].map((z) => line(589, z - 7, 603, z + 7)).join(""),
        edge,
        1.2,
      ),
  );
  stage = 1;
  slab(-18, -14, 0, 566, 380, 8);
  plane(
    0,
    8,
    path(
      repeat(19, (i) => line(i * 30 - 10, -12, i * 30 - 10, 366)) +
        repeat(13, (i) => line(-18, i * 30, 548, i * 30)),
      dim,
      0.46,
    ),
  );
  slab(17, 18, 8, 496, 307, 14);
  stage = 2;
  slab(46, 35, 22, 420, 240, 102, ink, ink);
  glass(1, 276, 46, 22, 420, 102, 11);
  glass(2, 467, 35, 22, 240, 102, 6);
  screen(1, 278, 46, 22, 102, 102, 4);
  concrete(2, 471, 54, 22, 63, 102);
  for (const x of [22, 152, 344, 485]) slab(x, 304, 22, 9, 10, 101);
  // Wide front steps
  for (let i = 0; i < 6; i++) slab(194, 368 - i * 9, -4 + i * 4, 119, 10, 5);
  stage = 3;
  slab(-5, -4, 123, 540, 354, 16);
  plane(1, 350, path(line(-5, 133, 535, 133), edge, 0.55));
  slab(34, 18, 139, 451, 235, 111, ink, ink);
  glass(1, 254, 34, 139, 451, 111, 10);
  glass(2, 486, 18, 139, 235, 111, 6);
  concrete(1, 263, 35, 139, 85, 111);
  screen(2, 488, 24, 139, 105, 111, 5);
  // deep brise-soleil and terrace
  for (const x of [7, 22, 37, 52, 67, 82, 97, 112, 127, 142])
    slab(x, 269, 139, 4, 67, 111, "#33383a", "#202629");
  rail(1, 340, 148, 139, 371);
  rail(2, 519, 0, 139, 340);
  stage = 4;
  slab(-5, -4, 250, 540, 354, 16);
  plane(
    0,
    266,
    rect(5, 6, 520, 333, "#191e21", mid, 0.85) +
      path(
        repeat(41, (i) => line(7 + i * 13, 6, 7 + i * 13, 339)),
        dim,
        0.44,
      ),
  );
  // Upper pavilion, parapet and pergola
  slab(45, 20, 267, 282, 170, 82, ink, ink);
  glass(1, 191, 45, 267, 282, 82, 8);
  glass(2, 328, 20, 267, 170, 82, 5);
  screen(1, 192, 45, 267, 94, 82);
  slab(29, 8, 349, 325, 222, 11);
  plane(
    0,
    360,
    rect(38, 17, 307, 203, "#1b2023", edge, 0.8) +
      rect(42, 21, 299, 195, "none", mid, 0.6) +
      path(line(42, 21, 341, 216) + line(42, 216, 341, 21), dim, 0.6),
  );
  rail(1, 337, 6, 266, 516);
  rail(2, 522, 6, 266, 331);
  plane(
    0,
    360,
    path(
      line(-70, 8, 414, 8) +
        line(354, -100, 354, 300) +
        line(29, -80, 29, 315) +
        line(-85, 230, 438, 230),
      mid,
      0.63,
    ),
  );
  stage = 5;
  plane(
    2,
    535,
    path(
      line(350, -43, 350, 403) + line(-40, 266, 435, 266),
      hot,
      1,
      "none",
      true,
    ),
  );
  plane(1, 350, path(line(-80, 139, 588, 139), hot, 1, "none", true));
  plane(
    2,
    535,
    path(
      line(-52, 0, -52, 300) +
        line(-68, 0, 0, 0) +
        line(-68, 139, 0, 139) +
        line(-68, 266, 0, 266),
      mid,
      0.8,
    ) +
      path(
        [0, 139, 266].map((y) => line(-60, y - 6, -44, y + 6)).join(""),
        edge,
        1,
      ),
  );
  const labels = [
    [133, 450, 0, "6 000", 18],
    [402, 450, 0, "6 000", 18],
    [626, 183, 0, "8 400", -27],
    [553, -66, 137, "+3.600", 0],
    [553, -66, 266, "+7.200", 0],
  ] as const;
  for (const [x, z, y, t, r] of labels) {
    const p = project(basis(), x, z, y);
    out +=
      '<text data-pin="' +
      [x, z, y, r].join(" ") +
      '" transform="translate(' +
      p.join(" ") +
      ") rotate(" +
      r +
      ')" text-anchor="middle" fill="#bec4c3" font-size="13">' +
      t +
      "</text>";
  }
  for (const [x, z, y] of [
    [535, 350, 266],
    [535, 350, 139],
    [-5, 350, 139],
    [535, 350, 0],
  ]) {
    const p = project(basis(), x, z, y);
    out +=
      '<g data-pin="' +
      [x, z, y, 0].join(" ") +
      '" transform="translate(' +
      p.join(" ") +
      ')"><circle r="9" fill="#ff632633" stroke="' +
      hot +
      '"/><circle r="3.8" fill="' +
      hot +
      '"/></g>';
  }
  return out;
}
