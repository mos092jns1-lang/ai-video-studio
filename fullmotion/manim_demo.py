# -*- coding: utf-8 -*-
"""Manim — محرك التحريك الرياضي الاحترافي (60fps) للشروحات والمعلومات.
اختبار عربي: اهتم بتمرير XDG_DATA_HOME حتى يجد Pango خط Almarai."""
from manim import *

class PyramidsDemo(Scene):
    def construct(self):
        title = Text("أسرار الأهرامات", font="Almarai", weight=BOLD, font_size=56)
        title.set_color(YELLOW)
        py = Polygon([-2.6, -1.2, 0], [0, 1.6, 0], [2.6, -1.2, 0])
        py.set_fill(GOLD_E, 0.85).set_stroke(YELLOW_A, 2)
        sun = Circle(radius=0.5, color=ORANGE).set_fill(ORANGE, 0.95).shift(UP * 2.4 + RIGHT * 3.2)
        ground = Line([-5, -1.2, 0], [5, -1.2, 0], color="#D2B48C")
        self.play(FadeIn(sun, scale=0.4), Create(ground), run_time=0.8)
        self.play(DrawBorderThenFill(py, run_time=2))
        self.play(Write(title), run_time=1.6)
        self.play(Rotate(py, angle=TAU / 10, about_point=py.get_center()),
                  Circumscribe(title, color=RED, run_time=2))
        self.wait(0.6)
