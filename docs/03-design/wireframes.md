# Wireframes

## Main screen

```
+--------------------------------------------------------------+
|  Todo Manager                                    [ Stats ]    |
|  Total 8   Pending 5   Done 3   Overdue 1                    |
+--------------------------------------------------------------+
|  Search: [____________]  Status: [All v]  Priority: [All v]  |
+--------------------------------------------------------------+
|  Add task                                                    |
|  Title:       [______________________________]              |
|  Description: [______________________________]              |
|  Priority: [Medium v]   Due: [yyyy-mm-dd]      [ Add ]       |
+--------------------------------------------------------------+
|  [ ] Write report        HIGH    due 2026-12-20   [Edit][Del]|
|  [ ] Fix login bug       HIGH    due 2026-12-10 OVERDUE [..] |
|  [x] Buy milk            LOW     -                [Edit][Del]|
+--------------------------------------------------------------+
```

## Interaction notes

- Checkbox toggles completion immediately.
- Overdue rows highlighted in red with an OVERDUE badge.
- Validation errors from the API are shown under the form.
- Filters re-query the API on change (search is debounced).
