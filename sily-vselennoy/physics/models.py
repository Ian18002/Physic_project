from django.db import models
from django.utils.text import slugify


class Category(models.Model):
    """Раздел физики, например «Механика»."""

    name = models.CharField("Название", max_length=100)
    slug = models.SlugField(
        "Адрес",
        max_length=120,
        unique=True,
        blank=True,
        allow_unicode=True,
    )
    description = models.TextField("Описание", blank=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name, allow_unicode=True)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"


class Force(models.Model):
    """Физическая сила, закон или тема."""

    class ScenePosition(models.TextChoices):
        AFTER_DEFINITION = "after_definition", "После определения"
        AFTER_FORMULA = "after_formula", "После формулы"
        AFTER_TASKS = "after_tasks", "После задач и примеров"
        BOTTOM = "bottom", "В конце страницы"

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="forces",
        verbose_name="Категория",
    )
    title = models.CharField("Название", max_length=200)
    slug = models.SlugField(
        "Адрес",
        max_length=220,
        unique=True,
        blank=True,
        allow_unicode=True,
    )
    definition = models.TextField("Определение")
    explanation = models.TextField("Объяснение", blank=True)
    formula = models.CharField("Формула", max_length=200, blank=True)
    formula_explanation = models.TextField("Расшифровка формулы", blank=True)
    applications = models.TextField("Применение в жизни", blank=True)
    interesting_fact = models.TextField("Интересный факт", blank=True)
    interactive_code = models.TextField(
        "HTML-код интерактивной сцены",
        blank=True,
        help_text="Вставьте готовый HTML-код сцены, например тег iframe.",
    )
    scene_position = models.CharField(
        "Где показывать интерактивную сцену",
        max_length=20,
        choices=ScenePosition.choices,
        default=ScenePosition.AFTER_FORMULA,
    )
    published = models.BooleanField("Опубликовано", default=True)
    created_at = models.DateTimeField("Создано", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлено", auto_now=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title, allow_unicode=True)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    class Meta:
        verbose_name = "Сила / закон"
        verbose_name_plural = "Силы и законы"
        ordering = ["-created_at"]


class Example(models.Model):
    """Пример применения силы из реальной жизни."""

    force = models.ForeignKey(
        Force,
        on_delete=models.CASCADE,
        related_name="examples",
        verbose_name="Сила",
    )
    title = models.CharField("Название примера", max_length=200)
    description = models.TextField("Описание")
    order = models.PositiveIntegerField("Порядок", default=1)

    def __str__(self):
        return self.title

    class Meta:
        verbose_name = "Пример"
        verbose_name_plural = "Примеры"
        ordering = ["order", "title"]


class ForceIllustration(models.Model):
    """Изображение, прикреплённое к разделу материала."""

    class Section(models.TextChoices):
        DEFINITION = "definition", "В блоке определения и теории"
        FORMULA = "formula", "В блоке формулы и параметров"
        EXAMPLES = "examples", "В блоке примеров"
        TASK = "task", "В блоке задачи и решения"

    force = models.ForeignKey(
        Force,
        on_delete=models.CASCADE,
        related_name="illustrations",
        verbose_name="Сила",
    )
    section = models.CharField(
        "Раздел",
        max_length=20,
        choices=Section.choices,
        default=Section.DEFINITION,
    )
    image = models.ImageField(
        "Изображение",
        upload_to="forces/illustrations/",
    )
    caption = models.CharField(
        "Поясняющая подпись",
        max_length=255,
        blank=True,
    )
    order = models.PositiveIntegerField("Порядок", default=0)

    def __str__(self):
        if self.caption:
            return self.caption
        return f"Иллюстрация ({self.get_section_display()})"

    class Meta:
        verbose_name = "Иллюстрация"
        verbose_name_plural = "Иллюстрации"
        ordering = ["section", "order", "id"]


class Problem(models.Model):
    """Задача с условием, решением и ответом."""

    force = models.ForeignKey(
        Force,
        on_delete=models.CASCADE,
        related_name="problems",
        verbose_name="Сила",
    )
    title = models.CharField("Название задачи", max_length=200)
    condition = models.TextField("Условие")
    solution = models.TextField("Решение", blank=True)
    answer = models.CharField("Ответ", max_length=200, blank=True)
    order = models.PositiveIntegerField("Порядок", default=1)

    def __str__(self):
        return self.title

    class Meta:
        verbose_name = "Задача"
        verbose_name_plural = "Задачи"
        ordering = ["order", "title"]