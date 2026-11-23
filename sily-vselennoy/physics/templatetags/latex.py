import re

from django import template

register = template.Library()

LATEX_HINT = re.compile(r"\\[a-zA-Z]+|[_^](?:\{|\\|[A-Za-z0-9])")
DISPLAY_MATH = re.compile(r"(?<!\\)\[([\s\S]*?)(?<!\\)\]")
INLINE_MATH = re.compile(r"(?<!\\)\(([^()\r\n]*)\)")
PLACEHOLDER = "\ue000{}\ue001"


@register.filter
def latex(value):
    if not value:
        return value

    text = str(value)
    display_formulas = []

    def replace_display(match):
        inner = match.group(1)
        if not LATEX_HINT.search(inner):
            return match.group(0)

        placeholder = PLACEHOLDER.format(len(display_formulas))
        display_formulas.append("\\[" + inner + "\\]")
        return placeholder

    def replace_inline(match):
        inner = match.group(1)
        if not LATEX_HINT.search(inner):
            return match.group(0)

        return "\\(" + inner + "\\)"

    text = DISPLAY_MATH.sub(replace_display, text)
    text = INLINE_MATH.sub(replace_inline, text)

    for index, formula in enumerate(display_formulas):
        text = text.replace(PLACEHOLDER.format(index), formula)

    return text
