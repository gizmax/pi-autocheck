"""Textová podoba dokladu. Jen skládá text z hodnot spočítaných jinde."""
from .dates import due_date, fmt_date
from .discount import line_base
from .money import fmt, fmt_number, fmt_qty
from .totals import summarize


def render(invoice):
    s = summarize(invoice)
    kind = "DOBROPIS" if s["total"] < 0 else "FAKTURA"
    out = [f"{kind} {invoice.number}",
           f"Odběratel: {invoice.customer}",
           f"Vystaveno: {fmt_date(invoice.issued)}",
           f"Splatnost: {fmt_date(due_date(invoice.issued, invoice.due_days))}",
           "",
           f"{'Položka':<28} {'Množství':>9} {'Cena':>12} {'Sleva':>6} {'Základ':>13}"]
    for line in invoice.lines:
        sleva = f"{fmt_qty(line.discount_pct)} %" if line.discount_pct else ""
        out.append(f"{line.name[:28]:<28} {fmt_qty(line.qty):>9} {fmt_number(line.unit_price):>12} "
                   f"{sleva:>6} {fmt_number(line_base(line)):>13}")
    out.append("")
    if invoice.discount:
        out.append(f"Sleva na dokladu: {fmt(-invoice.discount)}")
    for g in s["groups"]:
        out.append(f"Sazba {g['pct']} %: základ {fmt(g['base'])}, DPH {fmt(g['vat'])}")
    out.append(f"Celkem: {fmt(s['total'])}")
    if invoice.cash:
        out.append(f"Zaokrouhlení: {fmt(s['rounding'])}")
    out.append(f"K úhradě: {fmt(s['to_pay'])}")
    return "\n".join(out) + "\n"
