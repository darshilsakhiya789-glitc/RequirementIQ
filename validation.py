"""Basic deterministic checks, separate from the LLM's semantic review."""
from collections import Counter


def check_plan(plan):
    warnings = []
    requirements = plan["requirements"]
    all_requirements = requirements["functional"] + requirements["non_functional"]
    requirement_ids = [item["id"] for item in all_requirements]
    known_ids = set(requirement_ids)

    for item_id, count in Counter(requirement_ids).items():
        if count > 1:
            warnings.append(f"Duplicate requirement ID: {item_id}")

    for group, prefix in [(requirements["functional"], "FR-"),
                          (requirements["non_functional"], "NFR-")]:
        for item in group:
            if not item["id"].startswith(prefix):
                warnings.append(f"Unexpected requirement ID format: {item['id']}")

    sections = {
        "User stories": plan["stories"]["items"],
        "Database tables": plan["database"]["tables"],
        "API endpoints": plan["api"]["endpoints"],
        "Test cases": plan["tests"]["items"],
        "Milestones": plan["milestones"]["items"],
    }

    for section, items in sections.items():
        for item in items:
            label = item.get("id") or item.get("name") or item.get("path")
            refs = set(item["requirement_ids"])
            if not refs:
                warnings.append(f"{section} / {label}: no requirement reference.")
            for unknown_id in sorted(refs - known_ids):
                warnings.append(f"{section} / {label}: unknown requirement {unknown_id}.")

    for section in ["User stories", "Test cases", "Milestones"]:
        items = sections[section]
        for item_id, count in Counter(item["id"] for item in items).items():
            if count > 1:
                warnings.append(f"{section}: duplicate ID {item_id}.")

    tested_ids = set()
    for test in sections["Test cases"]:
        tested_ids.update(test["requirement_ids"])
    for item in all_requirements:
        if item["status"] == "stated" and item["id"] not in tested_ids:
            warnings.append(f"No test case references stated requirement {item['id']}.")

    endpoints = [(item["method"], item["path"]) for item in sections["API endpoints"]]
    for endpoint, count in Counter(endpoints).items():
        if count > 1:
            warnings.append(f"Duplicate API endpoint: {endpoint[0]} {endpoint[1]}.")

    for table, count in Counter(item["name"] for item in sections["Database tables"]).items():
        if count > 1:
            warnings.append(f"Duplicate database table: {table}.")

    previous_milestones = set()
    for milestone in sections["Milestones"]:
        for dependency in milestone["depends_on"]:
            if dependency not in previous_milestones or dependency == milestone["id"]:
                warnings.append(
                    f"{milestone['id']}: dependency {dependency} is not an earlier milestone."
                )
        previous_milestones.add(milestone["id"])

    return warnings
