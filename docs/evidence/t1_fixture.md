# T1 Golden Fixture

- **Created (file modification time, UTC):** `2026-11-15T16:44:53.308814+00:00`
- **File:** [orders_t1.xlsx](../../fixtures/t1/golden/orders_t1.xlsx)
- **Sheet name:** `orders`
- **SHA-256:** `bad64456728a01c9aea8edcecde01755e8a53934b2fa6429b7b935d05717596e`
- **Result:** Read back with `openpyxl`; one sheet named `orders`, exact cell matrix below, and all `Units` values are integers.

```text
[['Record', 'Region', 'Description', 'Units'],
 ['R-1001', 'North', 'Cable', 4],
 ['R-1002', 'West', 'Tea', 2],
 ['R-1003', 'South', 'Paper', 3]]
```

created by code, not by LibreOffice

## Exact command and script

Run from the repository root in PowerShell. The PowerShell here-string was piped to `python -`:

```powershell
@'
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from openpyxl import Workbook, load_workbook

path = Path("fixtures/t1/golden/orders_t1.xlsx")
path.parent.mkdir(parents=True, exist_ok=True)
rows = [
    ["Record", "Region", "Description", "Units"],
    ["R-1001", "North", "Cable", 4],
    ["R-1002", "West", "Tea", 2],
    ["R-1003", "South", "Paper", 3],
]
workbook = Workbook()
sheet = workbook.active
sheet.title = "orders"
for row in rows:
    sheet.append(row)
workbook.save(path)

check = load_workbook(path, read_only=True, data_only=True)
assert check.sheetnames == ["orders"]
readback = check["orders"]
matrix = [list(row) for row in readback.iter_rows(values_only=True)]
assert matrix == rows
assert all(isinstance(row[3], int) for row in matrix[1:])
print("sheet_name:", readback.title)
print("matrix:", matrix)
print("sha256:", sha256(path.read_bytes()).hexdigest())
print("creation_utc:", datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat())
check.close()
'@ | python -
```
