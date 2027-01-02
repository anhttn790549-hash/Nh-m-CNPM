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

## TEST-VERSION-002

- Requirement: PRJ-RQ-CORE-03
- Actors: Administrator, Project Test Member
- Record: TASK-A
- Method: Two Wizards opened with the same initial version.
- Initial blocker version: 1
- Administrator update: SUCCESS
- Version after first update: 2
- Member stale update: REJECTED
- Conflict notification: DISPLAYED
- Final blocker version: 2
- Final value: TEST-VERSION-002: Administrator cập nhật trước.
- Result: PASS

### Limitations

- Verified through two browser sessions.
- Concurrent database transactions not yet tested.
- Direct ORM writes outside Wizard still require review.
- PRJ-AC-03 remains NOT VERIFIED.

## TEST-ORM-001

- Requirement: PRJ-RQ-CORE-03
- Record: TASK-ORM-001
- Task ID: 9
- Initial blocker version: 0
- Method: Direct ORM write to blocker fields.
- Write result: SUCCESS
- Final blocker version: 0
- Rollback: COMPLETED
- Result: FAIL (VERSION CHECK BYPASS)

### Finding

Direct `project.task.write()` can update blocker fields without
providing `expected_version`.

The blocker version is not incremented by this path.

### Required Fix

- Enforce expected-version validation for blocker updates.
- Lock the task record before checking the version.
- Increment the version atomically.
- Preserve native Task updates that do not modify blocker fields.

## TEST-WIZARD-002

- Requirement: PRJ-RQ-CORE-03
- Record: TASK-A
- Method: Update blocker through Wizard after direct ORM write protection.
- Initial blocker version: 2
- Final blocker version: 3
- Final reason: TEST-WIZARD-002: Wizard hoạt động sau khi bảo vệ ORM.
- Update result: SUCCESS
- Chatter tracking: RECORDED
- Blocked timestamp: PRESERVED
- Native task stage: UNCHANGED
- Result: PASS

### Remaining limitations

- Concurrent database transactions have not been tested.
- Other privileged write paths require review.
- PRJ-AC-03 remains NOT VERIFIED.

## AUTOMATED TEST RESULTS

- Requirement: PRJ-RQ-CORE-03
- Environment: Odoo 19.0
- Database: CNPM_Project_Test_Auto
- Module: erp_project_student
- Test class: TestStudentBlocker
- Executed test cases: 5
- Failed: 0
- Errors: 0
- Result: PASS

### Coverage

- Blocker requires a reason.
- Direct ORM write protection.
- Wizard updates blocker.
- Blocker version increment.
- Stale version rejection.
- Native Task update remains functional.

### Limitations

- Concurrent database transactions not yet tested.
- Privileged write paths require additional review.
- PRJ-AC-03 remains NOT VERIFIED.

## AUTOMATED REGRESSION TEST - VERSION CONFLICT

- Requirement: PRJ-RQ-CORE-03
- Database: CNPM_Project_Test_Auto
- Module: erp_project_student
- Automated test cases executed: 6
- Failed: 0
- Errors: 0
- Result: PASS

### Scope

- Existing blocker tests remain passing.
- Sequential stale-version rejection test passes.
- True concurrent database transactions are not yet tested.

### Acceptance

PRJ-AC-03: NOT VERIFIED

## CONCURRENT TRANSACTION TEST - VERIFIED

Requirement: PRJ-RQ-CORE-03

Environment:
- Odoo 19.0
- Database: CNPM_Project_Test_Auto

### Execution

- Transaction A: COMMITTED
- Transaction B: SerializationFailure
- SQLSTATE: 40001
- Final blocker version: 1
- Final blocker reason: Transaction A update
- Concurrent overwrite: NOT OBSERVED
- Cleanup: COMPLETED

### Result

PASS - The tested concurrent update did not overwrite
the committed update from Transaction A.

### Limitations

- Verified for one concurrent-update scenario.
- Additional concurrency and retry cases remain.
- Privileged write paths require review.
- PRJ-AC-03 remains NOT VERIFIED.

## AUTOMATED BLOCKER ACCESS TESTS

Requirement: PRJ-RQ-CORE-03

Environment:
- Odoo: 19.0
- Database: CNPM_Project_Test_Auto

### Results

- TEST-ACCESS-001: Administrator updates blocker - PASS
- TEST-ACCESS-002: User without task write access denied - PASS
- TEST-ACCESS-003: User without task write access cannot open wizard - PASS

Summary:
- Executed: 3 tests
- Failed: 0
- Errors: 0
- Result: PASS

### Limitations

- Verified using automated test users.
- Project record-rule restrictions were observed.
- Privileged write paths require additional review.
- Direct URL access and report export require separate coverage.
- PRJ-AC-03 remains NOT VERIFIED.

## PRIVILEGED WRITE TESTS

Requirement: PRJ-RQ-CORE-03

Environment:
- Odoo 19.0
- Database: CNPM_Project_Test_Auto

Results:
- TEST-SUDO-001: Direct blocker write using sudo is rejected - PASS
- TEST-SUDO-002: Normal task write using sudo succeeds - PASS

Regression:
- Total executed tests: 11
- Failed: 0
- Errors: 0
- Result: PASS

Limitations:
- Other privileged write paths require review.
- Full business-role authorization remains subject to G0.
- PRJ-AC-03 remains NOT VERIFIED.

## MF-04 MILESTONE ACCEPTANCE TESTS

Requirement: PRJ-RQ-CORE-04

Environment:
- Odoo: 19.0
- Database: CNPM_Project_Test_Auto

### Automated Results

- MF04-TEST-001: Create acceptance as draft - PASS
- MF04-TEST-002: Link project and milestone - PASS
- MF04-TEST-003: Reject missing evidence - PASS
- MF04-TEST-004: Reject missing evidence version - PASS
- MF04-TEST-005: Submit with required sample data - PASS

Summary:
- Executed: 5
- Failed: 0
- Errors: 0
- Result: PASS

### Remaining Work

- Attach actual evidence files.
- Preserve evidence document versions.
- Check required tasks before acceptance.
- Implement reviewer authorization after G0.
- Implement accept/return decisions with audit history.

PRJ-AC-04: NOT VERIFIED

## MF-04 - Milestone Acceptance Evidence

Environment:
- Odoo 19
- Database: CNPM_Project_Test_Auto

### Manual Tests

| Test ID | Scenario | Result |
|---|---|---|
| MF04-MAN-001 | Create acceptance record | PENDING |
| MF04-MAN-002 | Upload evidence attachment | PENDING |
| MF04-MAN-003 | Submit acceptance request | PENDING |
| MF04-MAN-004 | Reopen and verify attachment | PENDING |

### Automated Tests

- Result: PENDING
- Failed: PENDING
- Errors: PENDING

### Remaining

- Attachment access control
- Evidence version protection
- Reviewer authorization
- Acceptance/return decisions

PRJ-AC-04: NOT VERIFIED

## MF04-SEC-01 - Evidence Attachment Validation

Environment:
- Odoo 19
- Database: CNPM_Project_Test_Auto

### Automated Test Results

- Reject submission without attachment: PASS
- Submit with valid attachment: PASS
- Reject repeated submission: PASS
- Previous acceptance tests: PASS
- Module regression: PASS

### Regression Summary

- Failed: 0
- Errors: 0
- Confirmed test result: 18 tests

### Remaining Work

- Attachment access control
- Evidence version locking
- Reviewer authorization
- Accept/return workflow

PRJ-AC-04: NOT VERIFIED

## MF04-SEC-02 - Evidence Locking

Environment:
- Odoo 19
- Database: CNPM_Project_Test_Auto

### Verification

- Lock evidence description after submission: PENDING
- Lock evidence version after submission: PENDING
- Lock attachment relationship after submission: PENDING
- Reject return to draft: PENDING
- Reject direct submission without evidence: PENDING
- Allow draft evidence updates: PENDING

### Automated Tests

- MF-04 test count: PENDING
- Failed: PENDING
- Errors: PENDING

### Remaining

- Direct ir.attachment modification protection
- Reviewer authorization
- Accept/return workflow

PRJ-AC-04: NOT VERIFIED

## MF04-SEC-03A - Attachment Content Protection

Environment:
- Odoo: 19
- Database: CNPM_Project_Test_Auto

### Automated Results

- Draft attachment can be edited: PASS
- Submitted attachment content modification rejected: PASS
- Submitted attachment deletion rejected: PASS
- Submitted attachment rename rejected: PASS
- Submitted attachment public access rejected: PASS
- Unrelated attachment can be edited: PASS

### Summary

- Executed: 6
- Failed: 0
- Errors: 0
- Result: PASS

### Remaining

- Reviewer authorization
- Accept/return workflow
- Attachment access review
- Evidence version audit

PRJ-AC-04: NOT VERIFIED

## MF04-SEC-03B - Reviewer Authorization

Environment:
- Odoo: 19
- Database: CNPM_Project_Test_Auto

### Reviewer Tests

- Reviewer can accept submitted acceptance: PASS
- Reviewer can return with reason: PASS
- Return without reason rejected: PASS
- Creator self-approval rejected: PASS
- Draft acceptance cannot be approved: PASS
- Repeated approval rejected: PASS
- Direct state change rejected: PASS
- Reviewer evidence modification rejected: PASS
- Review note locked after decision: PASS

### Automated Results

- Reviewer tests: PASS
- Module regression: PASS
- Failed: PASS
- Errors: PASS

### Remaining

- Confirm G0 reviewer authorization policy
- Attachment read/download access review
- Full PRJ-AC-04 acceptance verification

PRJ-AC-04: NOT VERIFIED