"""Who is due for a visit: the newest visit of each woman or child, when its next-visit date has come."""
import json
from datetime import date

from .calls import name_key


def person(fields: dict) -> tuple[str, str]:
    """A woman is her name and her husband's; a child, the name and the mother's. Spelling and script don't matter."""
    return name_key(fields.get("name", "")), name_key(fields.get("husband_name") or fields.get("mother_name") or "")


def due(rows, today: date | None = None) -> list[dict]:
    """rows: (visit_type, fields_json, recorded_at), any order. Overdue first, then due today."""
    today = today or date.today()
    newest: dict = {}
    for vt, fj, at in rows:
        f = json.loads(fj) if isinstance(fj, str) else fj
        k = (vt, *person(f))
        if f.get("name") and (k not in newest or at > newest[k][2]):
            newest[k] = (vt, f, at)
    out = []
    for vt, f, at in newest.values():
        try:
            nv = date.fromisoformat(str(f.get("next_visit", ""))[:10])
        except ValueError:
            continue
        if nv <= today:
            out.append({"visit_type": vt, "name": f["name"], "husband_name": f.get("husband_name"),
                        "mother_name": f.get("mother_name"), "next_visit": nv.isoformat(), "days_late": (today - nv).days})
    return sorted(out, key=lambda d: -d["days_late"])
