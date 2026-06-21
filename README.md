# Close Duplicate Issues — Keep First (Cortex XSIAM)

Closes duplicate issues produced by a Cortex XSIAM correlation rule that re-fires
on the same resource. For each group of issues that share the same resource
identifier, it keeps the **earliest** issue and closes every later duplicate as
`Resolved - Dismissed`. Run it on a schedule (Job) to keep duplicate noise down.

Built for an OCI NIC rule (`rule_id:421`) that re-fires every 10 minutes on the
same VNIC, but it generalizes to any correlation rule (see *Reuse* below).

## Contents

| File | Type | Purpose |
|------|------|---------|
| `Close_Duplicate_NIC_Issues.yml` | Playbook | Fetches open issues from the rule, groups/keeps-first, closes duplicates, then closes its own job incident |
| `KeepFirstCloseDuplicates.py` | Automation (script) | Groups the fetched issues by resource identifier, outputs the list of duplicate IDs to close |

## How it works

1. Clear previous run context.
2. `getIssues` — fetch open issues from the target rule (`rule_id:<id> -status:Closed`) into `FoundIssues`.
3. If any issues found, run `KeepFirstCloseDuplicates` — group by resource key, keep earliest, write duplicate IDs to `IssuesToClose`.
4. If `IssuesToClose` is not empty, `closeInvestigation` those IDs as `Resolved - Dismissed`.
5. Close the current job incident so the Job completes cleanly.

The script outputs a summary line per run:
`Issues: N | unique resources kept: X | duplicates to close: Y | skipped (no key, left open): Z`
If `skipped` equals the total issue count, the dedup key field is wrong — nothing is closed (safe failure).

## Install (Cortex XSIAM)

1. **Script** — import `KeepFirstCloseDuplicates.py` as an automation named `KeepFirstCloseDuplicates`.
   (No imports needed; `demisto` is injected at runtime.)
2. **Playbook** — import `Close_Duplicate_NIC_Issues.yml`. It references the script by name, so import the script first.
3. **Confirm the dedup key** — open a couple of issues from the rule and confirm the field holding the unique resource identifier matches `PRIMARY_KEY_FIELD` in the script.
4. **Dry run** — temporarily detach the close task, run the playbook, and check the `IssuesToClose` value and the summary line before letting it close anything.
5. **Schedule** — create a Job (Investigation & Response → Automation → Jobs), type Scheduled, pointing at this playbook. Match the interval to the rule cadence (e.g. 10–15 min).

## Reuse for another correlation rule

Clone both files and change only these fields:

| File | Field | Example value | Change to |
|------|-------|---------------|-----------|
| `Close_Duplicate_NIC_Issues.yml` | task #1 `getIssues` → `query` | `rule_id:421 -status:Closed` | `rule_id:<NEW_RULE_ID> -status:Closed` |
| `Close_Duplicate_NIC_Issues.yml` | playbook `name` | `[BR] Close Duplicate NIC Issues - keep first` | a name for the new rule |
| `KeepFirstCloseDuplicates.py` | `PRIMARY_KEY_FIELD` | `CustomFields.vnicocid` | the field holding the unique resource ID for the new rule |
| `KeepFirstCloseDuplicates.py` | `FALLBACK_KEY_FIELDS` | `["CustomFields.privateip", "name"]` | sensible fallbacks for the new resource (optional) |

Notes:
- If the new rule dedups on the **same** field, change only `rule_id` in the playbook — the script can be shared as-is.
- Find the rule ID by testing `!getIssues query="rule_id:<id>"` in the War Room until it returns the rule's issues.
- To avoid editing code per rule, consider promoting `PRIMARY_KEY_FIELD` to a script argument so one script serves every Job.

## Notes / limitations

- This closes duplicates **after** creation; it does not prevent them. Pair with the rule's own suppression to reduce volume at the source.
- The dedup key must uniquely identify the resource. A non-discriminating key (e.g. a static issue name) collapses distinct resources into one group — verify before scheduling.
