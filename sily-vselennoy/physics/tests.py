from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .models import Category, Example, Force, Problem
from .templatetags.latex import latex as latex_filter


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
