"""Rebuild the frozen extract, verifying Public Health Scotland source files."""
import csv
import hashlib
from datetime import datetime
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
SOURCE = "https://www.opendata.nhs.scot/dataset/"
DIAGNOSTICS = SOURCE + "3d1f49b2-f770-492f-82c9-ebefdc56ece4/resource/"
FILES = {
    "waits": (DIAGNOSTICS + "10dfe6f3-32de-4039-84c2-7e7794a06b31/download/diagnostics_by_board_october_2026.csv",
              "63215dfc086aedda934bebab28041c4409c4b85933e3b0bfae03f85637b87938"),
    "national_waits": (DIAGNOSTICS + "df75544f-4ba1-488d-97c7-30ab6258270d/download/diagnostics_scotland_october_2026.csv",
                       "e6dd9a4eadebf97a91c0c62d5d2132e5f2f5de0c5cbdd2203bd04990798ab03c"),
    "tests": (DIAGNOSTICS + "ec46205b-9bc4-4036-a9e7-bd375fe03d9c/download/diagnostics_activity_by_board_october_2026.csv",
              "37a71cda2f8342f2b88af31f3fd47d16782bb48c45f279b9a3109e529512faea"),
    "national_tests": (DIAGNOSTICS + "fcb9f1e6-ccf3-47eb-a893-30b2637cf0a5/download/diagnostics_activity_scotland_october_2026.csv",
                       "1506b90400accaf7c37fb518df12ae569fd594824e22543c4e7c962e546a0c56"),
    "boards": (SOURCE + "9f942fdb-e59e-44f5-b534-d6e17229cc7b/resource/652ff726-e676-4a20-abda-435b98dd7bdc/download/hb14_hb19.csv",
               "da823e0c3a2c04ca7582f9d2ab6f64ee246ca1656d45295f5aab8d8423112306"),
    "special": (SOURCE + "65402d20-f0f1-4cee-a4f9-a960ca560444/resource/0450a5a2-f600-4569-a9ae-5d6317141899/download/special-health-boards_19022021.csv",
                "33f1f91f0de1607cac69f22dac2aec9145828e4ab824509a9d20074474233cf6"),
}


def rows(key):
    url, fingerprint = FILES[key]
    path = ROOT / ".cache" / (key + ".csv")
    path.parent.mkdir(exist_ok=True)
    if not path.exists():
        with urlopen(url, timeout=120) as response:
            path.write_bytes(response.read())
    if hashlib.sha256(path.read_bytes()).hexdigest() != fingerprint:
        raise ValueError(f"Source changed for {key}. Inspect {path} before updating.")
    with path.open(encoding="cp1252", newline="") as stream:
        yield from csv.DictReader(stream)


def extract():
    labels = {r["HB"]: r["HBName"].removeprefix("NHS ") for r in rows("boards")
              if not r["HBDateArchived"]}
    labels.update({r["SHB"]: r["SHBName"].replace("\xa0", " ").removeprefix("The ")
                   for r in rows("special")})
    labels["S92000003"] = "Scotland"
    observations = []
    for key in ("waits", "tests", "national_waits", "national_tests"):
        tests = key.endswith("tests")
        for row in rows(key):
            month = row["Month" if tests else "MonthEnding"]
            if row["DiagnosticTestDescription"] != "MRI" or not "20251101" <= month <= "20261031":
                continue
            if tests and row["WaitingTime"] != "Total":
                continue
            if row["NumberOnListQF"] or not row["NumberOnList"].isdigit():
                raise ValueError(f"Flagged or missing observation in {key} for {month}")
            board = row.get("HBT") or row["Country"]
            measure = "tests" if tests else row["WaitingTime"]
            observations.append((datetime.strptime(month, "%Y%m%d").date(), board,
                                 measure, int(row["NumberOnList"])))
    names = [(code, labels[code]) for code in sorted({o[1] for o in observations})]
    for file, header, records in [
        ("providers", ("code", "name"), names),
        ("mri", ("month_end", "board", "measure", "n"), sorted(observations)),
    ]:
        with (ROOT / "data" / (file + ".csv")).open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(header)
            writer.writerows(records)


if __name__ == "__main__":
    extract()
