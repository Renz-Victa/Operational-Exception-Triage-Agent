import json
import csv

from pydantic import BaseModel, EmailStr, ConfigDict, ValidationError
from datetime import date
from pathlib import Path
from datetime import datetime, timezone

CSV_PATH = Path("config/critical_materials.csv")
QUARANTINE_DIR = Path("data/quarantine")

def read_rows(CSV_PATH):
  with CSV_PATH.open("r", newline="", encoding="utf-8-sig") as file:
    return list(csv.DictReader(file))

class Material(BaseModel):
  model_config = ConfigDict(extra="forbid")
  material_id: str
  material_name: str
  description: str
  supplier: str
  criticality_level: str
  current_stock: int
  reorder_point: int
  lead_time_days: int
  unit_cost: int
  currency: str
  location: str
  risk_level: str
  alternative_material: str
  alternative_supplier: str
  last_order_date: date
  next_expected_delivery: date
  status: str

def validate_action(data):
  required = ["action", "query", "confidence"]
  if not isinstance(data, dict):
      return False 
  if not 0 <= data["confidence"] <= 1:
    return False
  for key in required:
    if key not in data:
      return False 
  
  return True

def validate_rows(rows: list[dict]) -> list[Material]:
  valid_rows = []
  for row_number, row in enumerate(rows, start=1):
    try: 
      user = Material.model_validate(row)
      valid_rows.append(user)

    except ValidationError as exc:
      quarantine_row(
        row_number=row_number,
        row=row,
        error=exc,
      )

  return valid_rows

def quarantine_row(
    row_number: int,
    row: dict,
    error: ValidationError
) -> None:
  timestamp = datetime.now(timezone.utc).isoformat()

  quarantine_record = {
    "timestampt": timestamp,
    "row_number": row_number,
    "reason": "schema_validation_failed",
    "errors": error.errors(),
    "row": row,
  }

  filename = QUARANTINE_DIR / f"row{row_number}.json"

  filename.write_text(
    json.dumps(quarantine_record, indent=2, default=str),
    encoding="utf-8",
  )

  print(
    f"{QUARANTINE_DIR} row={row_number} "
    f"reason=schema_validation_failed "
    f"details={error.errors()}"
  )

def main():
  data = {
    "action": "query",
    "query": "latest material",
    "confidence": 0.8
  }

  validate_action(data)
  rows = read_rows(CSV_PATH)
  valid_users = validate_rows(rows)
  print(f"Valid rows: {len(valid_users)}")

if __name__ == "__main__":
  main()