"""Readable presentation of the eight generated specification sections."""
import re


def escape_text(value):
    # Treat generated and user-entered content as text, not Markdown or HTML.
    value = " ".join(str(value).split())
    value = value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"([\\`*_\[\]#|])", r"\\\1", value)


def bullet_list(values, empty="None specified."):
    if not values:
        return escape_text(empty)
    return "\n".join(f"- {escape_text(value)}" for value in values)


def refs(ids):
    return ", ".join(escape_text(value) for value in ids) if ids else "Not linked"


def table(headers, rows):
    if not rows:
        return "No entries specified."
    header = "| " + " | ".join(headers) + " |"
    separator = "| " + " | ".join(["---"] * len(headers)) + " |"
    body = ["| " + " | ".join(escape_text(value) for value in row) + " |" for row in rows]
    return "\n".join([header, separator] + body)


def requirement_block(heading, items):
    lines = [f"### {heading}"]
    if not items:
        lines.append("No requirements in this category were identified.")
    for item in items:
        status = ("From your project description" if item["status"] == "stated"
                  else "Suggested — needs your approval")
        lines.append(
            f"**{escape_text(item['id'])} — {escape_text(item['description'])}**\n\n"
            f"*{status}*\n\n"
            f"{escape_text(item['basis'])}"
        )
    return "\n\n".join(lines)


def section_blocks(plan):
    """Each section contains small, readable cards instead of raw data."""
    result = {}
    requirements = plan["requirements"]
    result["Requirements"] = [
        "### Who will use the application?\n\n"
        + bullet_list(requirements["actors"], "No user roles were specified."),
        requirement_block("Functional requirements — what the app should do", requirements["functional"]),
        requirement_block("Non-functional requirements — quality and performance",
                          requirements["non_functional"]),
    ]

    blocks = []
    for gap in plan["gaps"]["items"]:
        label = "Missing detail" if gap["category"] == "missing" else "Needs clarification"
        blocks.append(
            f"### {escape_text(gap['question'])}\n\n"
            f"*{label}*\n\n**Why it matters:** {escape_text(gap['impact'])}\n\n"
            "**Possible options**\n\n"
            + bullet_list(gap["suggested_options"], "No option specified; discuss with the project owner.")
        )
    result["Missing details & questions"] = blocks or [
        "No significant missing details were identified. Review the requirements before development."
    ]

    blocks = []
    for story in plan["stories"]["items"]:
        blocks.append(
            f"### {escape_text(story['id'])} — {escape_text(story['actor'])}\n\n"
            f"**Goal:** {escape_text(story['goal'])}\n\n"
            f"**Benefit:** {escape_text(story['benefit'])}\n\n"
            "**Acceptance criteria — when this feature is complete**\n\n"
            + bullet_list(story["acceptance_criteria"])
            + f"\n\n*Related requirements: {refs(story['requirement_ids'])}*"
        )
    result["User stories"] = blocks or ["No user stories were identified."]

    database = plan["database"]
    blocks = []
    for item in database["tables"]:
        columns = [[c["name"], c["data_type"], c["constraint"]] for c in item["columns"]]
        blocks.append(
            f"### {escape_text(item['name'])}\n\n"
            f"{escape_text(item['purpose'])}\n\n"
            + table(["Field", "Data type", "Rules / constraints"], columns)
            + f"\n\n*Related requirements: {refs(item['requirement_ids'])}*"
        )
    if not blocks:
        blocks.append("No database tables have been proposed for this project.")
    if database["relationships"]:
        blocks.append("### How the tables relate\n\n" + bullet_list(database["relationships"]))
    if database["assumptions"]:
        blocks.append("### Design assumptions to review\n\n" + bullet_list(database["assumptions"]))
    result["Database design"] = blocks

    api = plan["api"]
    blocks = []
    for endpoint in api["endpoints"]:
        blocks.append(
            f"### {escape_text(endpoint['method'])} {escape_text(endpoint['path'])}\n\n"
            f"{escape_text(endpoint['purpose'])}\n\n"
            f"**Who can use it:** {escape_text(endpoint['access'])}\n\n"
            "**Information sent to the API**\n\n"
            + bullet_list(endpoint["request_fields"], "No input fields specified.")
            + "\n\n**Information returned**\n\n"
            + bullet_list(endpoint["response_fields"], "No response fields specified.")
            + f"\n\n*Related requirements: {refs(endpoint['requirement_ids'])}*"
        )
    if not blocks:
        blocks.append("No API endpoints have been proposed for this project.")
    if api["assumptions"]:
        blocks.append("### Design assumptions to review\n\n" + bullet_list(api["assumptions"]))
    result["API specifications"] = blocks

    blocks = []
    names = {
        "positive": "Normal use",
        "negative": "Invalid input or failure",
        "edge": "Boundary or unusual case",
    }
    for test in plan["tests"]["items"]:
        blocks.append(
            f"### {escape_text(test['id'])} — {escape_text(test['scenario'])}\n\n"
            f"*{names[test['category']]}*\n\n"
            f"**Expected result:** {escape_text(test['expected_result'])}\n\n"
            f"*Related requirements: {refs(test['requirement_ids'])}*"
        )
    if not blocks:
        blocks.append("No test cases were proposed.")
    blocks.append("*These are proposed test specifications, not executed tests.*")
    result["Test cases"] = blocks

    blocks = []
    for i, milestone in enumerate(plan["milestones"]["items"], start=1):
        dependency = (refs(milestone["depends_on"]) if milestone["depends_on"]
                      else "Can start independently")
        blocks.append(
            f"### Phase {i} — {escape_text(milestone['name'])}\n\n"
            f"*Milestone {escape_text(milestone['id'])}*\n\n"
            "**Tasks to complete**\n\n" + bullet_list(milestone["tasks"])
            + f"\n\n**Prerequisites:** {dependency}\n\n"
            + f"*Related requirements: {refs(milestone['requirement_ids'])}*"
        )
    result["Development milestones"] = blocks or ["No development milestones were proposed."]

    blocks = []
    for issue in plan["contradictions"]["issues"]:
        blocks.append(
            f"### {escape_text(issue['description'])}\n\n"
            f"*{escape_text(issue['severity'].title())} priority*\n\n"
            f"**Recommended fix:** {escape_text(issue['suggestion'])}\n\n"
            f"*Affected areas: {refs(issue['references'])}*"
        )
    if plan["validation_warnings"]:
        blocks.append("### Additional specification issues\n\n"
                      + bullet_list(plan["validation_warnings"]))
    if not blocks:
        blocks.append("No inconsistencies were identified in this draft.")
    limits = plan["contradictions"]["limitations"]
    blocks.append("### Before development\n\n"
                  + bullet_list(limits, "Review and confirm the plan with the project owner.")
                  + "\n\nThe review is a helpful check, not a guarantee that every issue has been found.")
    result["Consistency review"] = blocks

    return result


def sections(plan):
    """One Markdown string per section, useful for reports and testing."""
    return {name: "\n\n".join(blocks) for name, blocks in section_blocks(plan).items()}


def markdown_report(plan):
    text = f"# {escape_text(plan['requirements']['project_name'])} — development plan\n\n"
    text += "## Original idea\n\n" + escape_text(plan["idea"]) + "\n\n"
    text += "*Review suggested requirements and assumptions before implementation.*\n"
    for name, content in sections(plan).items():
        text += f"\n---\n\n## {name}\n\n{content}\n"
    return text
