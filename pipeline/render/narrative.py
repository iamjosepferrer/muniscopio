"""Rule-based sentences. Each one is tied to a threshold so the text never says more than the data."""
from config import MONTHS
from render.fmt import eur, missing, month_label, num, pct


def summary(r, year) -> str:
    out = [f"{r['name']} tiene {num(r['pop'])} habitantes a 1 de enero de {year}."]
    c = r["pop_chg10"]
    if not missing(c):
        if abs(c) < 1:
            out.append("Su población apenas ha cambiado en diez años.")
        else:
            out.append(f"Son un {num(abs(c), 1)} % {'más' if c > 0 else 'menos'} que hace diez años.")
    return " ".join(out)


def trajectory(r, year) -> str:
    out = []
    s = int(r["pop_streak"])
    if s <= -3:
        out.append(f"Encadena {abs(s)} años perdiendo población.")
    elif s >= 3:
        out.append(f"Encadena {s} años ganando población.")
    if int(r["pop_peak_year"]) == year:
        out.append(f"Nunca había tenido tantos habitantes desde {int(r['pop_first_year'])}.")
    elif not missing(r["pop_peak"]) and r["pop_peak"] > 0:
        drop = (r["pop"] / r["pop_peak"] - 1) * 100
        if drop <= -5:
            out.append(f"Su máximo fue en {int(r['pop_peak_year'])}, con {num(r['pop_peak'])} habitantes, "
                       f"un {num(abs(drop), 1)} % por encima de la cifra actual.")
    if not out:
        out.append(f"Desde {int(r['pop_first_year'])} su población ha variado un {pct(r['pop_chg_all'])}.")
    return " ".join(out)


def pulse(r, month) -> str:
    if r["paro_lt5"]:
        return f"En {month_label(month)} había menos de 5 personas en paro registrado. El SEPE no publica la cifra exacta."
    if missing(r["paro"]):
        return "No hay cifra de paro registrado publicada para este municipio."
    out = [f"En {month_label(month)} había {num(r['paro'])} personas en paro registrado"]
    y = r["paro_yoy"]
    if not missing(y) and r["paro"] >= 20:
        out[0] += ", sin apenas cambio respecto a un año antes." if abs(y) < 1 else \
            f", un {num(abs(y), 1)} % {'más' if y > 0 else 'menos'} que un año antes."
    else:
        out[0] += "."
    if not missing(r["paro_per100"]):
        out.append(f"Equivale a {num(r['paro_per100'], 1)} por cada 100 habitantes.")
    return " ".join(out)


def season(r, years) -> str:
    amp = r["season_amp"]
    if missing(amp):
        return ""
    hi, lo = MONTHS[int(r["season_peak"]) - 1], MONTHS[int(r["season_low"]) - 1]
    span = f"entre {years[0]} y {years[-1]}"
    if amp < 8:
        return f"El paro apenas cambia a lo largo del año ({span})."
    level = "muy marcada" if amp >= 40 else "marcada" if amp >= 20 else "moderada"
    return (f"Estacionalidad {level}: el paro suele tocar techo en {hi} y suelo en {lo}, "
            f"con {num(amp)} puntos de diferencia sobre la media anual ({span}).")


def income(r, year, peer_median) -> str:
    if missing(r["net_pc"]):
        return "El INE no publica la renta de este municipio."
    out = [f"La renta neta media fue de {eur(r['net_pc'])} por persona en {year}."]
    if not missing(peer_median) and peer_median > 0:
        d = (r["net_pc"] / peer_median - 1) * 100
        out.append("Está en línea con sus municipios similares." if abs(d) < 2 else
                   f"Un {num(abs(d), 1)} % {'por encima' if d > 0 else 'por debajo'} de la mediana de sus municipios similares.")
    return " ".join(out)


def traits(r, year, income_pct) -> list[str]:
    """Up to four short labels, each tied to a threshold. The map panel applies the same rules in app.js."""
    out = []
    if int(r["pop_peak_year"]) == year:
        out.append("Máximo histórico de población")
    s = int(r["pop_streak"])
    if s >= 3:
        out.append(f"Gana población desde hace {s} años")
    elif s <= -3:
        out.append(f"Pierde población desde hace {-s} años")
    c = r["pop_chg10"]
    if not missing(c) and c >= 20:
        out.append("Crecimiento fuerte en diez años")
    elif not missing(c) and c <= -15:
        out.append("Despoblación intensa")
    a = r["season_amp"]
    if not missing(a) and a >= 40:
        out.append("Paro muy estacional")
    elif not missing(a) and a >= 20:
        out.append("Paro estacional")
    if not missing(income_pct) and income_pct >= 90:
        out.append("Renta en el 10 % más alto")
    elif not missing(income_pct) and income_pct <= 10:
        out.append("Renta en el 10 % más bajo")
    if r["pop"] >= 100_000:
        out.append("Gran ciudad")
    elif r["pop"] < 500:
        out.append("Menos de 500 habitantes")
    return out[:4]
