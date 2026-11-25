import base64
import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from .models import Category, Example, Force, ForceIllustration, Problem
from .templatetags.latex import latex as latex_filter

ONE_PIXEL_GIF = base64.b64decode(
    "R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw=="
)


class PhysicsPagesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(
            name="Механика",
            description="Движение и силы",
        )
        cls.empty_category = Category.objects.create(
            name="Оптика",
            description="Свет и линзы",
        )
        cls.force = Force.objects.create(
            category=cls.category,
            title="Сила трения",
            definition="Сила, возникающая при соприкосновении поверхностей.",
            explanation="Она направлена против возможного движения.",
            formula="F = μN",
            formula_explanation="μ — коэффициент трения.",
            applications="Торможение и ходьба.",
            interesting_fact="Без трения не завязать узел.",
            published=True,
        )
        cls.draft = Force.objects.create(
            category=cls.category,
            title="Черновик",
            definition="Этот материал не опубликован.",
            published=False,
        )
        Example.objects.create(
            force=cls.force,
            title="Ходьба",
            description="Подошва отталкивается от поверхности.",
        )
        cls.problem = Problem.objects.create(
            force=cls.force,
            title="Брусок на поверхности",
            condition="m = 5 кг, μ = 0,3.",
            solution=(
                "F = μmg ≈ 14,7 Н.\r\n\r\n"
                "(p_1=100\\text{ кПа})\r\n\r\n"
                "[\r\n\\frac{V_1}{V_2}=\\frac{600}{200}=3\r\n]"
            ),
            answer="≈ 14,7 Н",
        )

    def test_home_page_renders_all_content(self):
        response = self.client.get(reverse("physics:home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Сила трения")
        self.assertContains(response, "Черновик")
        self.assertContains(response, "Механика")
        self.assertContains(response, "Оптика")

    def test_home_page_shows_more_than_six_forces(self):
        for index in range(7):
            Force.objects.create(
                category=self.category,
                title=f"Дополнительная сила {index}",
                definition="Проверка вывода полного списка.",
                published=False,
            )

        response = self.client.get(reverse("physics:home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Дополнительная сила 6")

    def test_catalog_lists_all_forces(self):
        response = self.client.get(reverse("physics:catalog"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Сила трения")
        self.assertContains(response, "Черновик")
        self.assertContains(response, "Оптика")

    def test_catalog_search_is_case_insensitive_for_cyrillic(self):
        response = self.client.get(reverse("physics:catalog"), {"q": "сила"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Сила трения")

    def test_catalog_filters_by_category(self):
        response = self.client.get(
            reverse("physics:catalog"),
            {"category": self.category.slug},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Сила трения")
        self.assertContains(response, "is-active")

    def test_detail_page_shows_examples_and_problems(self):
        response = self.client.get(
            reverse("physics:detail", args=[self.force.slug])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "F = μN")
        self.assertContains(response, "Ходьба")
        self.assertContains(response, "Брусок на поверхности")
        self.assertContains(response, "14,7 Н")
        self.assertContains(response, r"\(p_1=100\text{ кПа}\)")
        self.assertContains(response, r"\frac{V_1}{V_2}")

    def test_unpublished_detail_is_available(self):
        response = self.client.get(
            reverse("physics:detail", args=[self.draft.slug])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Черновик")

    def test_stored_latex_delimiters_survive_render(self):
        formula = r"\[ p=\frac{F}{S} \]"
        self.force.formula = formula
        self.force.save(update_fields=["formula"])
        self.force.refresh_from_db()

        self.assertEqual(self.force.formula, formula)

        response = self.client.get(
            reverse("physics:detail", args=[self.force.slug])
        )

        self.assertContains(response, formula)

    def test_mathjax_is_connected(self):
        response = self.client.get(reverse("physics:home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "MathJax-script")
        self.assertContains(
            response,
            "https://cdn.jsdelivr.net/npm/mathjax@3.2.2/es5/tex-mml-chtml.js",
        )
        self.assertContains(response, '"$", "$"')
        self.assertContains(response, '"$$", "$$"')

    def _detail_with_scene(self, position, code='<iframe title="test-scene"></iframe>'):
        self.force.interactive_code = code
        self.force.scene_position = position
        self.force.save(update_fields=("interactive_code", "scene_position"))
        return self.client.get(
            reverse("physics:detail", args=[self.force.slug])
        ).content.decode()

    def test_interactive_scene_position_defaults_to_after_formula(self):
        self.assertEqual(
            Force._meta.get_field("scene_position").default,
            Force.ScenePosition.AFTER_FORMULA,
        )

    def test_interactive_scene_after_definition(self):
        html = self._detail_with_scene(Force.ScenePosition.AFTER_DEFINITION)

        self.assertEqual(html.count('data-scene-position="after_definition"'), 1)
        self.assertEqual(html.count("test-scene"), 1)
        self.assertLess(html.index("test-scene"), html.index("02 · Применение"))

    def test_interactive_scene_after_formula(self):
        html = self._detail_with_scene(Force.ScenePosition.AFTER_FORMULA)

        self.assertEqual(html.count('data-scene-position="after_formula"'), 1)
        self.assertEqual(html.count("test-scene"), 1)
        self.assertGreater(html.index("test-scene"), html.index("formula-card__formula"))
        self.assertLess(html.index("test-scene"), html.index("meta-card"))

    def test_interactive_scene_after_tasks(self):
        html = self._detail_with_scene(Force.ScenePosition.AFTER_TASKS)

        self.assertEqual(html.count('data-scene-position="after_tasks"'), 1)
        self.assertEqual(html.count("test-scene"), 1)
        self.assertGreater(html.index("test-scene"), html.index("Задачи с решениями"))
        self.assertLess(html.index("test-scene"), html.index("Интересный факт"))

    def test_interactive_scene_at_bottom(self):
        html = self._detail_with_scene(Force.ScenePosition.BOTTOM)

        self.assertEqual(html.count('data-scene-position="bottom"'), 1)
        self.assertEqual(html.count("test-scene"), 1)
        self.assertGreater(html.index("test-scene"), html.index("Вернуться в каталог"))
        self.assertLess(html.index("test-scene"), html.rindex("</article>"))

    def test_interactive_scene_is_hidden_without_code(self):
        response = self.client.get(
            reverse("physics:detail", args=[self.force.slug])
        )

        self.assertNotContains(response, 'class="interactive-scene"')

    def test_interactive_scene_styles_are_isolated_in_iframe(self):
        code = "<style>body { background: #101214; }</style><p>Сцена</p>"
        html = self._detail_with_scene(Force.ScenePosition.AFTER_FORMULA, code)

        self.assertIn('class="interactive-scene__frame"', html)
        self.assertIn("&lt;style&gt;body", html)
        self.assertNotIn("<style>body", html)


class ForceIllustrationTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls._media_root = tempfile.mkdtemp()
        cls._media_override = override_settings(MEDIA_ROOT=cls._media_root)
        cls._media_override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._media_override.disable()
        shutil.rmtree(cls._media_root, ignore_errors=True)

    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(name="Механика")
        cls.force = Force.objects.create(
            category=cls.category,
            title="Сила трения",
            definition="Сила, возникающая при соприкосновении поверхностей.",
            explanation="Она направлена против возможного движения.",
            formula="F = μN",
            formula_explanation="μ — коэффициент трения.",
            applications="Торможение и ходьба.",
            interesting_fact="Без трения не завязать узел.",
            published=True,
        )

        def make_illustration(section, caption, order=0):
            return ForceIllustration.objects.create(
                force=cls.force,
                section=section,
                image=SimpleUploadedFile(
                    f"{section}-{order}.gif",
                    ONE_PIXEL_GIF,
                    content_type="image/gif",
                ),
                caption=caption,
                order=order,
            )

        make_illustration(
            ForceIllustration.Section.DEFINITION,
            "Схема определения",
            order=2,
        )
        make_illustration(
            ForceIllustration.Section.DEFINITION,
            "Первая схема определения",
            order=1,
        )
        make_illustration(
            ForceIllustration.Section.FORMULA,
            "Схема формулы",
        )
        make_illustration(
            ForceIllustration.Section.EXAMPLES,
            "Схема примера",
        )
        make_illustration(
            ForceIllustration.Section.TASK,
            "Схема задачи",
        )

    def test_illustrations_are_rendered_in_their_sections(self):
        html = self.client.get(
            reverse("physics:detail", args=[self.force.slug])
        ).content.decode()

        self.assertLess(
            html.index("01 · Определение"),
            html.index("Схема определения"),
        )
        self.assertLess(
            html.index("Схема определения"),
            html.index("02 · Применение"),
        )
        self.assertGreater(html.index("Схема формулы"), html.index("F = μN"))
        self.assertLess(html.index("Схема формулы"), html.index("meta-card"))
        self.assertGreater(html.index("Схема примера"), html.index("Из реальной жизни"))
        self.assertGreater(html.index("Схема задачи"), html.index("Задачи с решениями"))
        self.assertLess(html.index("Схема задачи"), html.index("Интересный факт"))

    def test_illustrations_use_order_and_lazy_loading(self):
        html = self.client.get(
            reverse("physics:detail", args=[self.force.slug])
        ).content.decode()

        self.assertLess(
            html.index("Первая схема определения"),
            html.index("Схема определения"),
        )
        self.assertIn("/media/forces/illustrations/", html)
        self.assertIn('loading="lazy"', html)
        self.assertIn('decoding="async"', html)

    def test_detail_without_illustrations_hides_gallery(self):
        ForceIllustration.objects.filter(force=self.force).delete()

        response = self.client.get(
            reverse("physics:detail", args=[self.force.slug])
        )

        self.assertNotContains(response, "illustration-gallery")


class ForceAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_superuser(
            username="teacher",
            email="teacher@example.com",
            password="test-password",
        )
        cls.category = Category.objects.create(name="Механика")
        cls.force = Force.objects.create(
            category=cls.category,
            title="Сила трения",
            definition="Сила, возникающая при соприкосновении поверхностей.",
        )

    def test_force_change_form_has_scene_fields(self):
        self.client.force_login(self.user)

        response = self.client.get(
            reverse("admin:physics_force_change", args=[self.force.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="interactive_code"')
        self.assertContains(response, 'name="scene_position"')
        self.assertContains(response, "После определения")
        self.assertContains(response, "В конце страницы")

    def test_force_change_form_has_illustration_inline(self):
        self.client.force_login(self.user)

        response = self.client.get(
            reverse("admin:physics_force_change", args=[self.force.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="illustrations-0-section"')
        self.assertContains(response, 'name="illustrations-0-image"')
        self.assertContains(response, 'name="illustrations-0-caption"')
        self.assertContains(response, 'name="illustrations-0-order"')
        self.assertContains(response, "В блоке формулы и параметров")


class LatexFilterTests(SimpleTestCase):
    def test_replaces_plain_inline_delimiters_with_latex(self):
        value = r"(p_1=100\text{ кПа})"

        self.assertEqual(
            latex_filter(value),
            r"\(p_1=100\text{ кПа}\)",
        )

    def test_replaces_plain_display_delimiters_with_latex(self):
        value = "[\r\n\\frac{V_1}{V_2}=\\frac{600}{200}=3\r\n]"

        self.assertEqual(
            latex_filter(value),
            "\\[\r\n\\frac{V_1}{V_2}=\\frac{600}{200}=3\r\n\\]",
        )

    def test_keeps_already_escaped_delimiters_unchanged(self):
        value = r"\(x^2\) and \[y^2\]"

        self.assertEqual(latex_filter(value), value)

    def test_keeps_plain_parentheses_without_latex_unchanged(self):
        value = "(F = ma) и [обычный текст]"

        self.assertEqual(latex_filter(value), value)

    def test_replaces_multiple_plain_formulas_in_one_value(self):
        value = r"(p_1=100) и [\frac{a}{b}]"

        self.assertEqual(
            latex_filter(value),
            r"\(p_1=100\) и \[\frac{a}{b}\]",
        )
