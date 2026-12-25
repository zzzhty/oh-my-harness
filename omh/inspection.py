"""Read the source catalog and summarize the planner's existing file decisions."""

import json
import re

from .projection import manifest, package_skills
from .provider import rt
from .transactions import data


def scalar(value, key, path):
    """Only unquoted, whitespace-separated # starts a YAML comment."""
    if value.startswith('"'):
        try:
            decoded, end = json.JSONDecoder().raw_decode(value)
        except json.JSONDecodeError:
            pass
        else:
            if re.fullmatch(r"(?:\s+#.*)?", value[end:]):
                return decoded
    elif value.startswith("'"):
        match = re.fullmatch(r"'((?:[^']|'')*)'(?:\s+#.*)?", value)
        if match:
            return match[1].replace("''", "'")
    elif not value.startswith(("|", ">")):
        return re.split(r"(?<!\S)#", value, maxsplit=1)[0].rstrip()
    rt.fail(f"Invalid single-line {key} in {path}", "OMH_CONTENT_INVALID")


def catalog_entry(directory):
    # OMH publishes name and description as single-line frontmatter scalars.
    # The full YAML validator is developer tooling, not a runtime dependency.
    path = directory / "SKILL.md"
    lines = data(path).decode("utf-8-sig").splitlines()
    fields = {}
    if lines and lines[0].rstrip() == "---":
        for line in lines[1:]:
            if line.rstrip() == "---":
                break
            key, sep, value = line.partition(":")
            if not sep or key not in ("name", "description"):
                continue
            value = scalar(value.strip(), key, path)
            if not value or not value.isprintable() or key in fields:
                rt.fail(f"Invalid single-line {key} in {path}", "OMH_CONTENT_INVALID")
            fields[key] = value
        else:
            rt.fail(f"Unclosed frontmatter in {path}", "OMH_CONTENT_INVALID")
    if (
        not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", fields.get("name", ""))
        or "description" not in fields
    ):
        rt.fail(f"Expected skill name and description in {path}", "OMH_CONTENT_INVALID")
    return dict(directory=directory.name, **fields)


def print_catalog(source, selected, as_json):
    packages = []
    seen = set()
    for package, directories in package_skills(source, manifest(source)):
        skills = []
        for directory in directories:
            entry = catalog_entry(directory)
            name = entry["name"]
            if name in seen:
                rt.fail(f"Duplicate catalog name: {name}", "OMH_CONTENT_INVALID")
            seen.add(name)
            if selected is None or selected in (name, f"{package.name}:{name}"):
                skills.append(entry)
        if skills:
            packages.append(dict(name=package.name, skills=skills))
    if selected is not None and not packages:
        rt.fail(f"Unknown skill: {selected}", "OMH_SKILL_NOT_FOUND")
    if as_json:
        print(json.dumps(dict(packages=packages)))
        return
    for package in packages:
        print(f"{package['name']} ({len(package['skills'])})")
        for entry in package["skills"]:
            label = entry["name"]
            if entry["directory"] != label:
                label += f" [{entry['directory']}]"
            print(f"  {label}  {entry['description']}")


def print_plan(changes, categories, operation, root, harness, as_json):
    groups = {}
    for change in changes:
        key = categories[change["path"]]
        counts = groups.setdefault(key, dict(add=0, update=0, remove=0))
        if change["before"] is None:
            counts["add"] += 1
        elif change["after"] is None:
            counts["remove"] += 1
        else:
            counts["update"] += 1
    summary = [dict(kind=kind, name=name, **groups[kind, name]) for kind, name in sorted(groups)]
    if as_json:
        print(json.dumps(dict(changes=[c["path"] for c in changes], summary=summary)))
        return
    print(f"{operation} into {root} ({harness}): {len(changes)} changes")
    actions = ("add", "update", "remove")
    print("  " + " · ".join(f"{a} {sum(s[a] for s in summary)}" for a in actions))
    for item in summary:
        detail = " · ".join(f"{a} {item[a]}" for a in actions if item[a])
        print(f"  {item['kind']} {item['name']}: {detail}")
