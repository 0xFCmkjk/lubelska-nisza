from django import template

register = template.Library()


@register.filter
def procent(udzial):
    """0.123 -> "12,3%" (polski separator dziesiętny)."""
    p = float(udzial) * 100
    if 0 < p < 0.1:
        return "<0,1%"
    return f"{p:.1f}".replace(".", ",") + "%"


@register.filter
def pytan(n):
    """Polska odmiana: 1 pytanie, 2 pytania, 5 pytań."""
    n = int(n)
    if n == 1:
        return "pytanie"
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return "pytania"
    return "pytań"


@register.filter
def liczba(n):
    """12345 -> "12 345" (spacja nierozdzielająca jako separator tysięcy)."""
    return f"{int(n):,}".replace(",", "\u00a0")


@register.filter
def trend(n):
    """Zmiana punktów ze znakiem: 12 -> "+12", -3 -> "−3", 0 -> "0"."""
    n = int(n)
    return f"+{n}" if n > 0 else f"\u2212{-n}" if n < 0 else "0"
