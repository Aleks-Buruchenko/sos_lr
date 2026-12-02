"""Export the code-first OpenAPI document to JSON and YAML files."""

import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.main import app
specification = app.openapi()
(ROOT / "openapi.json").write_text(
    json.dumps(specification, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)
(ROOT / "openapi.yaml").write_text(
    yaml.safe_dump(specification, allow_unicode=True, sort_keys=False, width=1000),
    encoding="utf-8",
)
print("OpenAPI files generated: openapi.json, openapi.yaml")
