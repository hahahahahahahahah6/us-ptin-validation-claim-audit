# PTIN documentation audit

A static auditor compares documentation statements with Python source
evidence, without running the inspected project. It recognizes calls to the
relevant `stdnum` module and a set of conventional function names. This is a
heuristic: inspect findings in context, especially when aliases or custom
wrappers are involved.

Install with `python3 -m pip install .` and run:

```sh
us-ptin-validation-claim-audit audit /path/to/project
us-ptin-validation-claim-audit audit /path/to/project --json --verbose
python3 -m us_ptin_validation_claim_audit audit . --ignore documented-ptin-validation-claim-false
```

The audit reads the root README and Markdown files under docs, ignoring
fenced blocks. It examines Python calls without executing them. Evidence
confined to tests produces a medium severity finding; production evidence
can contradict a negative statement. Examples and fixtures are treated as
test evidence.

Finding identifiers:

```text
documented-ptin-validation-claim-false
documented-no-ptin-validation-claim-false
```

Use `--ignore` with comma-separated finding identifiers (repeatable) to
suppress findings. Use `--fail-on` with comma-separated identifiers to
select findings that cause exit 1. Otherwise findings exit 2, a clean audit
exits 0, and usage or read errors exit 1. `--version` prints the version.
