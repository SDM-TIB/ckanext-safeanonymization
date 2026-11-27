[![License: AGPL v3](https://img.shields.io/github/license/SDM-TIB/ckanext-safeanonymization?color=blue)](LICENSE)

[![CKAN](https://img.shields.io/badge/ckan-2.10-orange.svg?style=flat-square)](https://github.com/ckan/ckan/tree/2.10) [![CKAN](https://img.shields.io/badge/ckan-2.9-orange.svg?style=flat-square)](https://github.com/ckan/ckan/tree/2.9)

# Safe Anonymization

`ckanext-safeanonymization` is a CKAN extension that adds a data-protection gate to the resource upload form.
Before a file can be added to a resource, the user has to state whether the file contains personal or otherwise sensitive data.
If it does, the file is anonymized with the SAFE service in an overlay and the anonymized file is attached to the resource automatically.
The report of the anonymization is stored with the resource and displayed on the resource page.

The extension provides the following features:

- a data-protection gate in the forms for creating and editing resources
- an overlay embedding the user interface of the SAFE service for anonymizing tabular files (CSV, XLS, XLSX)
- resource fields for the anonymization report (method, date, quality score, PII scan, and the treatment of each column)
- display snippets for [`ckanext-scheming`](https://github.com/ckan/ckanext-scheming) rendering the report in a human-readable way
- validators rejecting uploads via the API that are flagged as _anonymization required_

## Installation

As usual for CKAN extensions, you can install `ckanext-safeanonymization` as follows:

```bash
git clone git@github.com:SDM-TIB/ckanext-safeanonymization.git
pip install -e ./ckanext-safeanonymization
pip install -r ./ckanext-safeanonymization/requirements.txt
```

After installing the plugin, add `safeanonymization` to the plugins in your `ckan.ini`.

> [!NOTE]
> If you have `ckanext-scheming` installed, you have to mention `safeanonymization` before the scheming extension in your `ckan.ini`.
> Otherwise the scheming extension overrides the templates of the plugin.

## Configuration Options

- `ckanext.safeanonymization.service_url` the URL of the user interface of the SAFE service
  - Can be relative, e.g., `/anonymize/ui/index.html`, or absolute, e.g., `https://safe.example.org/ui/index.html`
  - Default: (none); the gate is not shown if no URL is set
- `ckanext.safeanonymization.enabled` a switch to disable the gate without removing the service URL
  - Default: `true` if `ckanext.safeanonymization.service_url` is set, `false` otherwise

The gate is only shown if file uploads are enabled in CKAN, i.e., if `ckan.storage_path` is set.

## Usage

The extension stores the anonymization report in resource fields.
Resource fields that are not part of the schema are dropped by CKAN when updating a resource.
Hence, you have to declare the fields in your `ckanext-scheming` schema.
The fields are filled by the gate; therefore, they are hidden in the form (`form_snippet: null`).

```yaml
resource_fields:
  # ... your other resource fields ...
  - field_name: anonymization_status
    label: Anonymization
    form_snippet: null
    validators: ignore_missing anonymization_reject_required scheming_choices
    choices:
      - value: anonymized
        label: Anonymized with SAFE
      - value: not_required
        label: No anonymization required

  - field_name: anonymization_method
    label: Anonymization method
    form_snippet: null
    validators: ignore_missing unicode_safe

  - field_name: anonymization_date
    label: Anonymized on (UTC)
    form_snippet: null
    validators: ignore_missing unicode_safe

  - field_name: anonymization_quality_score
    label: Anonymization quality score (0-1)
    form_snippet: null
    validators: ignore_missing unicode_safe

  - field_name: anonymization_pii_scan
    label: PII scan result
    form_snippet: null
    validators: ignore_missing unicode_safe

  - field_name: anonymization_pii_flagged_columns
    label: Anonymized columns
    form_snippet: null
    display_snippet: anonymization_columns.html
    validators: ignore_missing unicode_safe

  - field_name: anonymization_columns_copied_unchanged
    label: Columns copied unchanged (exempt)
    form_snippet: null
    display_snippet: anonymization_columns.html
    validators: ignore_missing unicode_safe

  - field_name: anonymization_report
    label: Anonymization report (JSON)
    form_snippet: null
    display_snippet: null  # machine-readable copy of all of the above; not shown in the resource table
    validators: ignore_missing anonymization_valid_report
```

`anonymization_columns.html` renders the lists of column names, one name per row.
The validator `anonymization_reject_required` rejects the value `required`, i.e., files flagged as _anonymization required_ cannot be uploaded via the API.
The validator `anonymization_valid_report` makes sure that `anonymization_report` contains a valid SAFE report of limited size.

The extension additionally ships the display snippet `anonymization_report.html`, which renders the report in a human-readable way.
To use it, set it as `display_snippet` of `anonymization_report` instead of `null`.

## Changelog

If you are interested in what has changed, check out the [changelog](CHANGELOG.md).

## License

`ckanext-safeanonymization` is licensed under AGPL-3.0, see the [license file](LICENSE).

## Development

The translations can be managed with the `Makefile`.
However, CKAN and its dependencies must be installed in the same environment for the commands to work.
