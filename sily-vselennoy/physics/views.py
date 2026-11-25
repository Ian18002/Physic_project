from django.shortcuts import get_object_or_404, render

from .models import Category, Force, ForceIllustration


def home(request):
    forces = Force.objects.select_related("category")
    categories = Category.objects.order_by("name")
    return render(
        request,
        "physics/home.html",
        {
            "forces": forces,
            "categories": categories,
        },
    )


def catalog(request):
    forces = Force.objects.select_related("category")
    categories = Category.objects.order_by("name")

    query = request.GET.get("q", "").strip()
    category_slug = request.GET.get("category", "")

    if category_slug:
        forces = forces.filter(category__slug=category_slug)
    if query:
        needle = query.casefold()
        forces = [
            force
            for force in forces
            if needle in force.title.casefold()
        ]

    return render(
        request,
        "physics/catalog.html",
        {
            "forces": forces,
            "categories": categories,
            "query": query,
            "selected_category": category_slug,
        },
    )


def force_detail(request, slug):
    force = get_object_or_404(
        Force.objects.select_related("category").prefetch_related(
            "examples",
            "problems",
            "illustrations",
        ),
        slug=slug,
    )
    examples = force.examples.all()
    problems = force.problems.all()
    illustrations_by_section = {
        section: []
        for section, _ in ForceIllustration.Section.choices
    }
    for illustration in force.illustrations.all():
        illustrations_by_section[illustration.section].append(illustration)

    return render(
        request,
        "physics/detail.html",
        {
            "force": force,
            "examples": examples,
            "problems": problems,
            "illustrations_by_section": illustrations_by_section,
        },
    )