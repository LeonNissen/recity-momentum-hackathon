"""Join explicit experiment app IDs; never attribute whole-workspace spending to this run."""

from datetime import datetime, timezone
from decimal import Decimal
import json

from hazard_ml.extreme_water.posthoc import HERE, read_json, sha


def collect():
    root = HERE.parents[1]
    raw = root / 'runs/extreme-audit'
    older = read_json(HERE.parent / 'scale_execution_audit.json')
    newer = read_json(HERE / 'historical_results/execution_audit.json')
    known = {row['app_id']: row for row in [*older['apps'], *newer['apps']]}
    if len(known) != older['app_count'] + newer['app_count']:
        raise ValueError('Duplicate app across experiment scopes')
    current = {row['app_id']: row for row in read_json(raw / 'apps.json')}
    stopped = {key: current.get(key, previous) for key, previous in known.items()}
    if not all(row['state'] == 'stopped' and int(row['tasks']) == 0 for row in stopped.values()):
        raise ValueError('An own app is still running; do not release compute reservations')
    billing = [row for row in read_json(raw / 'billing.json') if row['object_id'] in known]
    sums = {}
    for row in billing:
        app = row['object_id']
        sums[app] = sums.get(app, Decimal(0)) + Decimal(row['cost'])
    if not sums:
        raise ValueError('Empty billing intervals are not zero spending')
    total = sum(sums.values(), Decimal(0))
    if total > 80:
        raise ValueError('Current-round measured usage exceeds authorized cap')
    report = {'observed_utc': datetime.now(timezone.utc).isoformat(),
              'scope': 'Explicit app IDs for complete current ML round: i61+i75+i108; other chats excluded',
              'budget_usd': 80, 'account_limit_changed': False, 'apps': list(stopped.values()),
              'app_count': len(known), 'currently_listed_own_apps': len(set(current) & set(known)),
              'archived_stopped_receipt_apps': sorted(set(known) - set(current)),
              'status_note': 'CLI lists running/deployed/recently stopped apps. Older absent IDs retain their previously verified stopped receipts; no new jobs use them.',
              'all_own_apps_stopped_per_latest_receipts': True, 'pending_compute_reservation_usd': 0,
              'visible_metered_cost_by_app_usd': {key: float(value) for key, value in sums.items()},
              'visible_metered_total_usd': float(total),
              'new_i108_visible_metered_usd': float(sum((sums.get(row['app_id'], Decimal(0)) for row in newer['apps']), Decimal(0))),
              'unmetered_apps': sorted(set(known) - set(sums)), 'billing_rows': billing,
              'workspace_summary': read_json(raw / 'summary.json'),
              'billing_interval_requested_utc': {'inclusive_start': '2026-12-05', 'exclusive_end': '2026-12-07'},
              'billing_caveat': 'PROVISIONAL displayed resource cost, not a final invoice; recent intervals, failed starts, storage and transfer can lag or lack app attribution. The interval end includes the current UTC day, not projected spending. Default end=now with daily full intervals returned an empty list and was rejected.',
              'source_sha256': {name: sha(raw / name) for name in ('billing.json', 'apps.json', 'summary.json')}}
    (HERE / 'execution_audit.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    (HERE / 'budget.json').write_text(json.dumps({'current_round_cap_usd': 80,
        'includes': ['i61', 'i75', 'i108', 'all failed and pending attempts'],
        'new_ticket_initial_configured_reservation_usd': 12,
        'historical_configured_compute_bound_usd': newer['historical_configured_compute_bound_usd'],
        'status': 'complete', 'pending_compute_reservation_usd': 0,
        'visible_metered_total_usd': float(total), 'is_final_invoice': False,
        'account_limit_changed': False, 'audit': 'execution_audit.json'}, indent=2) + '\n')
    print(json.dumps({key: report[key] for key in ('app_count', 'currently_listed_own_apps', 'visible_metered_total_usd', 'new_i108_visible_metered_usd', 'unmetered_apps')}))


if __name__ == '__main__':
    collect()
