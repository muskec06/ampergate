# Rule files

Limits as data. A profile is a folder with profile.yaml (header, rule files, default data
pack) and rule files. Every rule: id, the built-in check it sets the limit for, element kind
(per-kind checks), value, unit, scope (voltage drop), `source` (document, year, article or
table) and `verified`. Severity and the comparison are fixed in code
(ampergate/rules/builtin.py). Schema and precedence: docs/rules.md.
