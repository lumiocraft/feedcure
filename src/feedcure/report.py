"""Text and JSON rendering."""

import json


def render_text(reports, quiet=False):
    lines = []
    errors = warnings = 0
    for report in reports:
        errors += len(report.errors)
        warnings += len(report.warnings)
        if not report.issues:
            if not quiet:
                lines.append("%s  ok  (%s, %d entries)" % (report.source, report.kind, report.entries))
            continue
        lines.append("%s  (%s, %d entries)" % (report.source, report.kind, report.entries))
        for issue in report.issues:
            lines.append("  %-7s %-22s %-24s %s" % (issue.level, issue.where or "-", issue.code, issue.message))
        lines.append("")
    lines.append(
        "%d feed%s checked: %d error%s, %d warning%s"
        % (
            len(reports),
            "" if len(reports) == 1 else "s",
            errors,
            "" if errors == 1 else "s",
            warnings,
            "" if warnings == 1 else "s",
        )
    )
    return "\n".join(lines)


def render_json(reports, version):
    return json.dumps(
        {
            "version": version,
            "feeds": [report.as_dict() for report in reports],
            "summary": {
                "feeds": len(reports),
                "errors": sum(len(report.errors) for report in reports),
                "warnings": sum(len(report.warnings) for report in reports),
            },
        },
        indent=2,
    )
