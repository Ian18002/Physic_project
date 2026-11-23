from django.shortcuts import get_object_or_404, render

from .models import Category, Force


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
        Force.objects.select_related("category"),
        slug=slug,
    )
    examples = force.examples.all()
    problems = force.problems.all()
    return render(
        request,
        "physics/detail.html",
        {
            "force": force,
            "examples": examples,
            "problems": problems,
        },
    )