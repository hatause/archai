from typing import Any

import yaml

from core import DATA
from photos import Photo
from schemas import AnalysisResult, Kind, Lang


def rubric(kind: Kind) -> dict[str, int]:
    weights: dict[str, int] = yaml.safe_load(
        (DATA / "rubrics" / f"{kind}.yaml").read_text(encoding="utf8")
    )["weights"]
    if sum(weights.values()) != 100:
        raise ValueError("Rubric weights must total 100")
    return weights


def demo(photo: Photo, kind: Kind, lang: Lang) -> AnalysisResult:
    def t(ru: str, kk: str, en: str) -> str:
        return {"ru": ru, "kk": kk, "en": en}[lang]

    variant = int(photo.phash, 16) % 5
    rows: dict[str, tuple[str, str, str]] = {
        "perspective": (
            t("Направление рёбер", "Қырлардың бағыты", "Edge direction"),
            t(
                "Дальнее ребро меняет наклон. Сравни его с осью построения.",
                "Алыс қырдың көлбеуі өзгерген. Оны осьпен салыстыр.",
                "The far edge changes slope. Compare it with the construction axis.",
            ),
            t(
                "Продли рёбра лёгкими линиями и проверь направление.",
                "Қырларды жіңішке сызықпен созып, бағытын тексер.",
                "Extend the edges lightly and check their direction.",
            ),
        ),
        "tone": (
            t("Плоская тень", "Көлеңке", "Flat shadow"),
            t(
                "Полутон сливается с тенью, объём теряется.",
                "Жартылай реңк көлеңкемен қосылып, көлем сезілмейді.",
                "The midtone blends into the shadow, flattening the volume.",
            ),
            t(
                "Отдели тень вторым слоем штриха.",
                "Көлеңкені екінші қабат штрихпен айқында.",
                "Separate the shadow with a second layer of hatching.",
            ),
        ),
        "proportions": (
            t("Пропорции формы", "Пішін пропорциялары", "Proportions"),
            t(
                "Верхняя часть шире основания. Сверь их отношение с натурой.",
                "Үстіңгі жағы табаннан кең. Нақты өлшеммен салыстыр.",
                "The top looks wider than the base. Check the ratio against the subject.",
            ),
            t(
                "Измерь ширину карандашом на вытянутой руке.",
                "Қолыңды созып, енін қарындашпен өлше.",
                "Measure the width with a pencil at arm’s length.",
            ),
        ),
        "ellipses": (
            t("Симметрия эллипса", "Эллипс симметриясы", "Ellipse symmetry"),
            t("Одна дуга круче другой.", "Бір доға екіншісінен тік.", "One arc is steeper."),
            t(
                "Отметь равные расстояния от оси.",
                "Осьтен бірдей қашықтықтарды белгіле.",
                "Mark equal distances from the axis.",
            ),
        ),
        "composition": (
            t("Баланс листа", "Парақтағы тепе-теңдік", "Page balance"),
            t(
                "Справа слишком мало свободного места.",
                "Оң жақта бос орын аз.",
                "The right margin is tight.",
            ),
            t(
                "Сравни поля с помощью бумажной рамки.",
                "Қағаз жақтаумен жиектерді салыстыр.",
                "Compare margins with a paper frame.",
            ),
        ),
        "line_quality": (
            t("Вес линии", "Сызық қалыңдығы", "Line weight"),
            t(
                "Оси спорят с контуром.",
                "Осьтер контурдан ажыратылмаған.",
                "Axes compete with the outline.",
            ),
            t(
                "Ослабь вспомогательные линии клячкой.",
                "Көмекші сызықтарды жұмсақ өшіргішпен бәсеңдет.",
                "Lift construction lines with a kneaded eraser.",
            ),
        ),
        "section_drawing": (
            t("Штриховка сечения", "Қима штрихтары", "Section hatching"),
            t("Шаг штриха меняется.", "Штрих аралығы өзгеріп тұр.", "Hatch spacing varies."),
            t("Наметь равные интервалы.", "Бірдей аралықтарды белгіле.", "Mark equal intervals."),
        ),
    }
    keys = [k for k in rubric(kind) if k in rows]
    selected = (keys[variant % len(keys) :] + keys[: variant % len(keys)])[:3]
    issues: list[dict[str, Any]] = []
    plan = []
    for i, k in enumerate(selected):
        title, why, action = rows[k]
        shape = {
            "perspective": "line",
            "ellipses": "ellipse",
            "tone": "box",
            "line_quality": "polyline",
        }.get(k, "point")
        x, y = [(0.28, 0.32), (0.65, 0.46), (0.37, 0.72)][i]
        pts = [dict(x=x, y=y)]
        if shape in ("line", "box", "polyline"):
            pts.append(dict(x=0.87, y=y + (0.13 if shape == "box" else -0.15)))
        if shape == "polyline":
            pts.append(dict(x=0.9, y=y))
        issues.append(
            dict(
                id=str(i + 1),
                category=k,
                severity=["high", "medium", "low"][i],
                title=title,
                explanation=why,
                annotation=dict(type=shape, points=pts, rx=0.14, ry=0.07, rotation=-12),
            )
        )
        plan.append(dict(order=i + 1, action=action, tool="HB" if k == "tone" else "2H"))
    marks: list[dict[str, Any]] = [
        dict(
            criterion=k,
            maximum=v,
            points=round(v * (0.62 + 0.046 * variant if k in selected else 0.94)),
        )
        for k, v in rubric(kind).items()
    ]
    return AnalysisResult.model_validate(
        dict(
            overall_score=sum(int(m["points"]) for m in marks),
            score_breakdown=marks,
            issues=issues,
            fix_plan=plan,
            exercises=[dict(task=p["action"], minutes=10 + i * 5) for i, p in enumerate(plan[:2])],
            tool_advice=[
                dict(
                    advice=t(
                        "Для построения попробуй 2H.",
                        "Құрылым үшін 2H қолданып көр.",
                        "Try 2H for construction.",
                    ),
                    product_category="2H",
                )
            ],
            references_used=[],
            disclaimer=t(
                "Учебная оценка. Решение принимает комиссия.",
                "Бұл оқу бағасы. Шешімді комиссия қабылдайды.",
                "Practice score only. The admissions panel decides.",
            ),
            quality_warning=t(
                "Слишком темно. Сними при рассеянном свете.",
                "Тым қараңғы. Жұмсақ жарықта түсір.",
                "Too dark. Retake in diffuse light.",
            )
            if photo.dark
            else None,
        )
    )
