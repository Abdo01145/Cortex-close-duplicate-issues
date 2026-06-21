PRIMARY_KEY_FIELD = "CustomFields.vnicocid"
FALLBACK_KEY_FIELDS = ["CustomFields.privateip", "name"]


def safe_get(obj, path):
    cur = obj
    for part in path.split("."):
        if isinstance(cur, dict):
            cur = cur.get(part)
        else:
            return None
        if cur is None:
            return None
    return cur


def get_key(issue):
    for path in [PRIMARY_KEY_FIELD] + FALLBACK_KEY_FIELDS:
        val = safe_get(issue, path)
        if val:
            return str(val)
    return ""


def output(message, issues_to_close):
    demisto.results({
        "Type": 1,
        "ContentsFormat": "text",
        "Contents": message,
        "EntryContext": {"IssuesToClose": issues_to_close},
    })


def main():
    ctx = demisto.context()
    issues = ctx.get("FoundIssues") if isinstance(ctx, dict) else None

    if not issues:
        output("No issues found; nothing to close.", [])
        return

    if isinstance(issues, dict):
        issues = [issues]

    groups = {}
    skipped_no_key = 0
    for issue in issues:
        key = get_key(issue)
        if not key:
            skipped_no_key += 1
            continue
        groups.setdefault(key, []).append(issue)

    to_close = []
    for items in groups.values():
        items.sort(key=lambda x: x.get("created", "") if isinstance(x, dict) else "")
        for dup in items[1:]:
            to_close.append(str(dup.get("id")))

    summary = (
        "Issues: {} | unique resources kept: {} | duplicates to close: {} | "
        "skipped (no key, left open): {}".format(
            len(issues), len(groups), len(to_close), skipped_no_key
        )
    )
    output(summary, to_close)


main()
