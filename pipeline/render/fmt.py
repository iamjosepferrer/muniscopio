"""Spanish number formatting and small text helpers."""
import html
import math

from config import MONTHS

esc = html.escape


def missing(v) -> bool:
    return v is None or (isinstance(v, float) and not math.isfinite(v))


def num(v, dec: int = 0) -> str:
    if missing(v):
        return "sin dato"
    s = f"{v:,.{dec}f}".replace(",", "_").replace(".", ",").replace("_", ".")
    return s


def eur(v) -> str:
    return "sin dato" if missing(v) else f"{num(v)} €"


def pct(v, dec: int = 1, sign: bool = True) -> str:
    if missing(v):
        return "sin dato"
    s = num(abs(v), dec)
    prefix = ("+" if v > 0 else "−" if v < 0 else "") if sign else ("−" if v < 0 else "")
    return f"{prefix}{s} %"


def month_label(yyyymm: int) -> str:
    return f"{MONTHS[yyyymm % 100 - 1]} de {yyyymm // 100}"


def ordinal(rank, total) -> str:
    return "sin dato" if missing(rank) else f"{num(rank)}.º de {num(total)}"
