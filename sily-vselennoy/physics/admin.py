from django.contrib import admin

from .models import Category, Example, Force, ForceIllustration, Problem


class ExampleInline(admin.TabularInline):
    model = Example
    extra = 1


class ProblemInline(admin.StackedInline):
    model = Problem
    extra = 0


class ForceIllustrationInline(admin.TabularInline):
    model = ForceIllustration
    extra = 1
    fields = ("section", "image", "caption", "order")
    ordering = ("section", "order")
    verbose_name = "Иллюстрация"
    verbose_name_plural = "Иллюстрации"


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Force)
class ForceAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "published", "updated_at")
    list_filter = ("category", "published")
    search_fields = ("title", "definition")
    list_editable = ("published",)
    prepopulated_fields = {"slug": ("title",)}
    fieldsets = (
        (
            None,
            {
                "fields": (
                    "category",
                    "title",
                    "slug",
                    "published",
                )
            },
        ),
        (
            "Содержание",
            {
                "fields": (
                    "definition",
                    "explanation",
                    "formula",
                    "formula_explanation",
                    "applications",
                    "interesting_fact",
                )
            },
        ),
        (
            "Интерактивная сцена",
            {
                "fields": (
                    "interactive_code",
                    "scene_position",
                )
            },
        ),
    )
    inlines = [ExampleInline, ProblemInline, ForceIllustrationInline]


@admin.register(Example)
class ExampleAdmin(admin.ModelAdmin):
    list_display = ("title", "force", "order")
    search_fields = ("title", "description")


@admin.register(Problem)
class ProblemAdmin(admin.ModelAdmin):
    list_display = ("title", "force", "order")
    search_fields = ("title", "condition")
