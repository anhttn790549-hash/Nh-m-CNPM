# MANUAL TEST RESULTS - PROJECT CUSTOM

## Environment

- Odoo: 19.0
- Database: cnpm_project_dev
- Module: erp_project_student
- Project: CNPM-TEST-001

## Blocker Tests

| Test ID | Description | Result |
|---|---|---|
| TEST-CUSTOM-001 | Custom field displayed and saved | PASS |
| TEST-BLOCKER-001 | Blocker data persisted | PASS |
| TEST-BLOCKER-004 | Removing blocker does not complete task | PASS |
| TEST-BLOCKER-005 | Blocking records timestamp | PASS |
| TEST-BLOCKER-006 | Editing reason preserves timestamp | PASS |
| TEST-BLOCKER-007 | Removing blocker clears timestamp | PASS |

## Access Control Tests

| Test ID | Description | Result |
|---|---|---|
| TEST-ACL-001 | Invited member accesses project | PASS |
| TEST-ACL-002 | Invited member opens TASK-A | PASS |
| TEST-ACL-003 | Invited member views blocker | PASS |
| TEST-ACL-004 | Invited member edits blocker | PASS (current access policy) |
| TEST-ACL-005A | Outsider cannot find private project | NOT VERIFIED |
| TEST-ACL-005B | Outsider denied direct task access | PASS |

## Pending Tests

- TEST-BLOCKER-002: Reject blocker without reason.
- TEST-ACL-005A: Verify outsider cannot see project in list.
- TEST-VERSION-001: Concurrent update conflict.
- Server-side access policy approval at G0.

## Notes

These are manual observations from the local
development database.

Passing individual tests does not mean
PRJ-AC-01 or PRJ-AC-03 is fully accepted.

## TEST-VERSION-001

- Actors: Administrator, Project Test Member
- Record: TASK-A
- Expected: Stale update rejected with conflict notification.
- Observed: Administrator's value remained after refresh.
- Conflict notification: Not observed.
- Result: INCONCLUSIVE
- Follow-up: Verify server-side version checking.

## OPTIMISTIC LOCKING IMPLEMENTATION

Requirement: PRJ-RQ-CORE-03

Current implementation:
- Blocker version field: implemented.
- Version displayed on task form: implemented.
- Expected-version check method: implemented.
- Server write-access check: added, pending test.

Not yet implemented:
- Atomic concurrency control.
- Mandatory expected_version for all blocker updates.
- UI integration with version-aware update.
- Automated concurrent transaction tests.

Status: IN PROGRESS

Acceptance: NOT VERIFIED

## SERVER-SIDE VERSION CHECK

Requirement: PRJ-RQ-CORE-03

Implementation:
- Write access check.
- Row lock using SELECT FOR UPDATE.
- Expected-version comparison.
- Version increment through ORM.

Limitations:
- Not yet tested with concurrent transactions.
- Standard task form still writes blocker fields directly.
- Version-aware UI not yet implemented.

Status: IN PROGRESS
Acceptance: NOT VERIFIED