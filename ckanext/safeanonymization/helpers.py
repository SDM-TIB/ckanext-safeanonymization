import datetime
import json
import math

import ckan.plugins.toolkit as tk

# Value of `anonymization_status` that means "this file must be anonymized first".
# The web form never sends it (it runs the anonymization overlay instead), so seeing it
# means a client that cannot anonymize, e.g. an API upload -> rejected.
REQUIRED_VALUE = 'required'

# Resource fields filled from the SAFE report (all optional, all hidden in the form: form_snippet null).
# The gate template submits them as hidden inputs - see templates/anonymization/gate.html.
ANON_FIELDS = [
    'anonymization_status',                   # anonymized | not_required
    'anonymization_report',                   # full report, JSON string
    'anonymization_method',
    'anonymization_date',
    'anonymization_quality_score',
    'anonymization_pii_scan',                 # "2 finding(s) in 1 column(s): name (PERSON)"
    'anonymization_pii_flagged_columns',
    'anonymization_columns_copied_unchanged',
]
MAX_REPORT_CHARS = 20000


# flat resource field -> key in the report's "treatment" block
_LIST_KEYS = {
    'anonymization_pii_flagged_columns': 'pii_flagged_columns',
    'anonymization_columns_copied_unchanged': 'columns_copied_unchanged',
}


def anonymization_config():
    """Template helper: settings for the upload gate.

    ckanext.safeanonymization.service_url   URL of the SAFE UI, relative (/anonymize/ui/index.html)
                                        or absolute (https://safe.example.org/ui/index.html)
    ckanext.safeanonymization.enabled       optional kill switch (default: on when service_url is set)
    """
    url = tk.config.get('ckanext.safeanonymization.service_url', '').strip()
    return {
        'enabled': tk.asbool(tk.config.get('ckanext.safeanonymization.enabled', bool(url))) and bool(url),
        'service_url': url,
        'fields': ANON_FIELDS,
    }


def anonymization_reject_required(value):
    """Schema validator for resource field `anonymization_status` (ckanext-scheming)."""
    if isinstance(value, str) and value.strip().lower() == REQUIRED_VALUE:
        raise tk.Invalid(tk._(
            'Files flagged as "anonymization required" cannot be uploaded via the API. '
            'Anonymize the file first (SAFE service) and upload the anonymized file.'))
    return value


def anonymization_valid_report(value):
    """Schema validator for resource field `anonymization_report`: JSON object of a SAFE report, size-limited."""
    if value is None or value == '':
        return value
    if isinstance(value, dict):
        value = json.dumps(value)
    if not isinstance(value, str) or len(value) > MAX_REPORT_CHARS:
        raise tk.Invalid(tk._('The anonymization report is too large'))
    try:
        data = json.loads(value)
    except ValueError:
        raise tk.Invalid(tk._('The anonymization report is not valid JSON'))
    if not isinstance(data, dict) or not str(data.get('schema', '')).startswith('safe-anonymization-report/'):
        raise tk.Invalid(tk._('Unknown anonymization report format'))
    return value


# ---------------------------------------------------------------------------------------------------
# Template helpers for the display snippets (templates/scheming/display_snippets/anonymization_*.html).
# The report is written by a browser, so everything is re-validated and coerced here; the templates only
# ever see plain strings, numbers and lists (and Jinja escapes them).
# ---------------------------------------------------------------------------------------------------
def _clean(value, limit=300):
    """One line, collapsed whitespace (column names may contain line breaks)."""
    return ' '.join(str(value).split())[:limit]


def _names(value):
    if not isinstance(value, list):
        return []
    return [n for n in (_clean(v) for v in value if v is not None) if n]


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if math.isfinite(value) else None


def _count(value):
    n = _number(value)
    return int(n) if n is not None else None


def anonymization_report(value):
    """Parsed SAFE report (dict) from the stored JSON string, or None if missing/invalid."""
    if isinstance(value, dict):
        data = value
    elif isinstance(value, str) and 0 < len(value) <= MAX_REPORT_CHARS:
        try:
            data = json.loads(value)
        except ValueError:
            return None
    else:
        return None
    if not isinstance(data, dict) or not str(data.get('schema', '')).startswith('safe-anonymization-report/'):
        return None
    return data


def anonymization_columns(data, field_name):
    """Column names for one of the two list fields, one entry per column.

    Taken from the JSON report (exact names, may contain commas); the flat comma-separated field is only
    the fallback when there is no report."""
    report = anonymization_report(data.get('anonymization_report'))
    key = _LIST_KEYS.get(field_name)
    if report and key:
        treatment = report.get('treatment')
        if isinstance(treatment, dict) and isinstance(treatment.get(key), list):
            return _names(treatment[key])
    text = data.get(field_name) or ''
    return [part.strip() for part in str(text).split(', ') if part.strip()]


def _created_text(value):
    try:
        return datetime.datetime.strptime(value, '%Y-%m-%dT%H:%M:%SZ').strftime('%Y-%m-%d %H:%M UTC')
    except (TypeError, ValueError):
        return _clean(value, 40) if value else ''


def anonymization_report_view(data):
    """View model for anonymization_report.html (None if the resource has no valid report)."""
    report = anonymization_report(data.get('anonymization_report'))
    if not report:
        return None
    treatment = report.get('treatment') if isinstance(report.get('treatment'), dict) else {}
    copied = _names(treatment.get('columns_copied_unchanged'))
    flagged = _names(treatment.get('pii_flagged_columns'))
    synthesized = _names(treatment.get('columns_synthesized'))
    columns = _names(report.get('columns')) or synthesized + [c for c in copied if c not in synthesized]

    scan = report.get('pii_scan') if isinstance(report.get('pii_scan'), dict) else None
    types = {}
    if scan and isinstance(scan.get('pii_types_by_column'), dict):
        for col, kinds in scan['pii_types_by_column'].items():
            types[_clean(col)] = _names(kinds)

    rows = [{'name': c, 'copied': c in copied, 'flagged': c in flagged, 'pii_types': types.get(c, [])}
            for c in columns]

    quality = report.get('quality') if isinstance(report.get('quality'), dict) else {}
    overall = _number(quality.get('overall_score'))
    properties = []
    if isinstance(quality.get('properties'), dict):
        for name, score in sorted(quality['properties'].items()):
            n = _number(score)
            if n is not None:
                properties.append({'name': _clean(name, 80), 'score': round(n, 3), 'percent': int(round(n * 100))})
    tool = report.get('tool') if isinstance(report.get('tool'), dict) else {}

    return {
        'method': _clean(report.get('method', ''), 200),
        'created': _created_text(report.get('created')),
        'rows': _count(report.get('rows')),
        'n_columns': len(columns),
        'columns': rows,
        'counts': {'copied': sum(1 for r in rows if r['copied']),
                   'flagged': sum(1 for r in rows if r['flagged'])},
        'quality': {'overall': round(overall, 3) if overall is not None else None,
                    'percent': int(round(overall * 100)) if overall is not None else None,
                    'properties': properties},
        'pii_scan': ({'findings': _count(scan.get('findings')) or 0,
                      'columns_affected': _count(scan.get('columns_affected')) or 0,
                      'high_confidence': _count(scan.get('high_confidence')) or 0} if scan else None),
        'tool': {'name': _clean(tool.get('name', ''), 80), 'safe_version': _clean(tool.get('safe_version') or '', 40),
                 'sdv_version': _clean(tool.get('sdv_version') or '', 40)},
        'json': json.dumps(report, indent=2, ensure_ascii=False),
    }
