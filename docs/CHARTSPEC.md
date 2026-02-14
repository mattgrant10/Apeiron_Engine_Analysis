# ChartSpec v1.0

## Contract
```json
{
  "schema_version": "1.0",
  "chart_id": "string",
  "chart_type": "string",
  "payload": {}
}
```

## Required Charts
1. `tail_heatmap`
- `chart_type`: `heatmap`
- payload keys: `lambda_u`, `lambda_l`, `flag_mask`

2. `tail_profile`
- `chart_type`: `line`
- payload keys: `tail_rows`

3. `sim_preview`
- `chart_type`: `line_bundle`
- payload keys: `sampled_paths`

## Compatibility Gate
Frontend must send accepted `schema_version`; backend only returns compatible specs.
