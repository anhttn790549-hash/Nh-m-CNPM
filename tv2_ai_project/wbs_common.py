SYS = "Sinh WBS dang JSON tu brief. Moi node phai dan source_spans. Thieu thong tin thi abstain."
NODE = {"type": "object", "additionalProperties": False, "properties": {
    "id": {"type": "string"}, "parent_id": {"type": ["string", "null"]},
    "type": {"enum": ["task", "milestone"]}, "name": {"type": "string"},
    "effort_hours": {"type": "number"}, "depends_on": {"type": "array", "items": {"type": "string"}},
    "source_spans": {"type": "array", "items": {"type": "string"}}},
    "required": ["id", "parent_id", "type", "name", "effort_hours", "depends_on", "source_spans"]}
SCHEMA = {"type": "object", "additionalProperties": False, "properties": {
    "abstain": {"type": "boolean"}, "missing_info": {"type": "array", "items": {"type": "string"}},
    "nodes": {"type": "array", "items": NODE, "maxItems": 50}},
    "required": ["abstain", "missing_info", "nodes"]}
