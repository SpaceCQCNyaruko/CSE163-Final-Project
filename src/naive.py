"""
Charlie Cheng, Zhongtian Liu
CSE 163
Measures what an off-the-shelf parse of the PDF reports would have given,
as a baseline for the verified tables that parse.py builds. The baseline is
the obvious first attempt, given the benefit of the doubt: pdfplumber's
extract_table() on every page, the outer label (state in the refugee
report, nationality in the SIV report) read from the first line of the
first column by matching the known state names and filled down, the inner
label read from the second column, and each row's Grand Total taken from
the last column. Every row is then compared with the verified table, and
the result is written to outputs/naive_parse.csv.
"""

import os

import pandas as pd
import pdfplumber

import parse

OUTPUTS = "outputs"
STATE = "Washington"
# parse.ARRIVAL_FILES points the two image-only years at their OCR output,
# so the original PDFs are named here.
ORIGINAL_PDFS = {
    2022: "FY 2022 Arrivals by State and Nationality as of 30 Sep 2022.pdf",
    2024: "FY 2024 Arrivals by State and Nationality as of "
          "30 Oct 2024_updated.pdf",
}


def outer_name(first_cell: str, source: str) -> str | None:
    """
    Returns the outer label of a table row from its first cell, whose first
    line extract_table() fills with the outer label and the first inner
    label of the group. In the refugee report the line starts with the
    state ('Alabama Afghanistan' -> 'Alabama'); in the SIV report it ends
    with one ('Afghanistan Alabama' -> 'Afghanistan'). The longest matching
    state name wins, so 'West Virginia' is not read as 'Virginia'. Returns
    None for an empty cell and the whole line if no state name matches.
    """
    first_line = first_cell.split("\n")[0].strip()
    if first_line == "":
        return None
    best = ""
    for state in parse.STATE_NAMES:
        if source == "refugee":
            matches = first_line == state or \
                first_line.startswith(state + " ")
        else:
            matches = first_line == state or \
                first_line.endswith(" " + state)
        if matches and len(state) > len(best):
            best = state
    if best == "":
        return first_line
    if source == "refugee":
        return best
    return first_line[:-len(best)].strip()


def naive_rows(path: str, source: str) -> pd.DataFrame:
    """
    Returns the rows extract_table() finds in a PDF report ('refugee' or
    'siv' source) that end in a count, with the columns outer (from
    outer_name, filled down from the last row that has one), label (None
    where the row has no inner label) and total. The Grand Total row is
    left out. A page without a text layer gives no rows.
    """
    rows = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            for row in page.extract_table() or []:
                last = (row[-1] or "").strip()
                total = parse.to_count(last) if last != "" else None
                first_cell = row[0] or ""
                if total is None or first_cell.startswith("Grand Total"):
                    continue
                label = (row[1] or "").strip()
                rows.append({"outer": outer_name(first_cell, source),
                             "label": label if label != "" else None,
                             "total": total})
    table = pd.DataFrame(rows, columns=["outer", "label", "total"])
    table["outer"] = table["outer"].ffill()
    return table


def compare(naive: pd.DataFrame, verified: pd.DataFrame,
            source: str) -> dict:
    """
    Returns how a naive table (from naive_rows) compares with the verified
    annual rows of the same report (columns state, printed_nationality and
    count). State subtotal rows (label 'Total') are left out of the naive
    table. Returns a dict with naive_total, printed_total, correct_share
    (the share of all arrivals that the naive table puts in a row with the
    right state, nationality and count), unlabeled_rows, rows, and the
    Washington totals wa_naive and wa_verified.
    """
    naive = naive[naive["label"] != "Total"]
    if source == "refugee":
        names = {"outer": "state", "label": "printed_nationality"}
    else:
        names = {"outer": "printed_nationality", "label": "state"}
    naive = naive.rename(columns=names)
    merged = naive.merge(verified, on=["state", "printed_nationality"],
                         how="left")
    printed = int(verified["count"].sum())
    correct = merged.loc[merged["total"] == merged["count"], "total"].sum()
    return {"naive_total": int(naive["total"].sum()),
            "printed_total": printed,
            "correct_share": float(correct / printed),
            "unlabeled_rows": int(naive[names["label"]].isna().sum()),
            "rows": len(naive),
            "wa_naive": int(naive.loc[naive["state"] == STATE,
                                      "total"].sum()),
            "wa_verified": int(verified.loc[verified["state"] == STATE,
                                            "count"].sum())}


def pdf_reports() -> list:
    """
    Returns (source, fiscal_year, path) for every PDF report of the
    refugee and SIV series, including the two image-only refugee years.
    """
    reports = []
    for year, name in parse.ARRIVAL_FILES.items():
        name = ORIGINAL_PDFS.get(year, name)
        if name.endswith(".pdf"):
            reports.append(("refugee", year,
                            os.path.join(parse.ARRIVALS_DIR, name)))
    for year, name in parse.SIV_FILES.items():
        reports.append(("siv", year, os.path.join(parse.SIV_DIR, name)))
    return reports


def main():
    arrivals = pd.read_csv(os.path.join(parse.OUT_DIR, "arrivals.csv"))
    annual = arrivals[arrivals["month"] == 13]
    results = []
    for source, year, path in pdf_reports():
        is_report = (annual["source"] == source) & \
            (annual["fiscal_year"] == year)
        result = compare(naive_rows(path, source), annual[is_report],
                         source)
        result["source"] = source
        result["fiscal_year"] = year
        results.append(result)
    table = pd.DataFrame(results)
    table["total_error"] = table["naive_total"] / table["printed_total"] - 1
    os.makedirs(OUTPUTS, exist_ok=True)
    table.to_csv(os.path.join(OUTPUTS, "naive_parse.csv"), index=False)
    print(table.round(3).to_string())


if __name__ == "__main__":
    main()
