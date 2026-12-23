"""PRJ-AI-01: kiem tra WBS JSON va cham diem. Chay: python wbs.py brief.json output.json"""
import json, sys
from graphlib import TopologicalSorter, CycleError

def validate(brief, out, max_nodes=50, max_depth=3):
    if not isinstance(out, dict) or not isinstance(out.get("nodes"), list):
        return ["sai cau truc: thieu nodes"]
    nodes, errs = out["nodes"], []
    if out.get("abstain"):
        return [] if not nodes and out.get("missing_info") else ["abstain phai rong va co missing_info"]
    need = {"id": str, "parent_id": (str, type(None)), "type": str, "name": str,
            "effort_hours": (int, float), "depends_on": list, "source_spans": list}
    for n in nodes:
        bad = [k for k, t in need.items() if not isinstance(n, dict) or k not in n or not isinstance(n[k], t)]
        if bad:
            return [f"node sai field: {bad}"]
    ids = {n["id"]: n for n in nodes}
    spans = {s["id"] for s in brief["spans"]}
    if len(ids) != len(nodes): errs.append("trung id")
    if not nodes or len(nodes) > max_nodes: errs.append("so node ngoai gioi han")
    names = set()
    for n in nodes:
        key = (n["parent_id"], n["name"].strip().lower())
        if key in names: errs.append(f"trung nhiem vu: {n['name']}")
        names.add(key)
        if n["type"] not in ("task", "milestone"): errs.append(f"{n['id']}: type sai")
        if n["effort_hours"] < 0: errs.append(f"{n['id']}: effort am")
        if not n["source_spans"] or set(n["source_spans"]) - spans:
            errs.append(f"{n['id']}: nguon thieu hoac khong ton tai")
        if set(n["depends_on"]) - set(ids): errs.append(f"{n['id']}: dependency khong ton tai")
        seen, p = {n["id"]}, n["parent_id"]
        while p is not None:
            if p not in ids or p in seen:
                errs.append(f"{n['id']}: cha khong hop le"); break
            seen.add(p); p = ids[p]["parent_id"]
        if len(seen) > max_depth: errs.append(f"{n['id']}: qua do sau")
    try:
        list(TopologicalSorter({n["id"]: n["depends_on"] for n in nodes}).static_order())
    except CycleError:
        errs.append("dependency bi vong")
    used = {s for n in nodes for s in n["source_spans"]}
    for s in brief["spans"]:
        if s.get("is_deliverable") and s["id"] not in used:
            errs.append(f"chua bao phu deliverable {s['id']}")
    return errs

def node_f1(gold, pred):
    """Khop ten chinh xac; can them cham tay hoac khop ngu nghia."""
    g = {n["name"].strip().lower() for n in gold["nodes"]}
    p = {n["name"].strip().lower() for n in pred["nodes"]}
    return 2 * len(g & p) / (len(g) + len(p)) if g or p else 1.0

if __name__ == "__main__":
    b, o = (json.load(open(f, encoding="utf-8")) for f in sys.argv[1:3])
    print(validate(b, o) or "HOP LE")
