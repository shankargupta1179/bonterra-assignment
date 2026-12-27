# Requirement mapping

Code paths are under `src/bridge/`, tests under `tests/`.

| ID | Implementation | Tests |
|---|---|---|
| R-01 | `domain/queries.py` `list_participants`, `list_funds` | `service/test_permissions.py` `test_ac16` |
| R-02 | `domain/commands.py` `create_request` | `service/test_workflow.py` `test_ac01` |
| R-03 | `commands.py` `approve_request` | `test_workflow.py` `test_ac01`, `ac03`, `ac04` |
| R-04 | `commands.py` `reject_request` | `test_workflow.py` `test_ac02` |
| R-05 | `commands.py` `record_payment`; `storage/schema.sql` `payments` | `test_workflow.py` `test_ac01` |
| R-06 | `queries.py` | `test_workflow.py` `test_list_requests_filters_and_totals` |
| R-07 | `domain/money.py` | `unit/test_money.py`; `test_workflow.py` `test_ac12` |
| R-08 | `commands.py` replay branches; unique keys in `schema.sql` | `service/test_retries.py` (`ac05`, `ac06`) |
| R-09 | `storage/database.py` `transaction` | `concurrency/test_competing_approvals.py`; `e2e` `test_ac13` |
| R-10 | `domain/service.py`, `permissions.py`, `server/__main__.py` | `test_permissions.py` (`ac08`, `ac10`, `ac14`); `e2e` `test_ac10` |
| R-11 | `org_id` in every query; composite keys in `schema.sql` | `test_permissions.py` `ac09`; `test_validation.py` `test_database_refuses_cross_nonprofit_rows` |
| R-12 | `database.py` rollback | `conftest.py` `assert_rejected` (compares all rows); `test_retries.py` `ac07` |
| R-13 | `domain/contracts.py`, `service.py`, `server/app.py` | `service/test_validation.py`; `e2e` `test_ac15` |
| R-14 | `storage/seed.py`, `admin.py` | `test_reset_is_repeatable`; `e2e` `test_server_does_not_create_a_database` |
| R-15 | `server/__main__.py` logging to stderr | `e2e` `test_ac15` (protocol parses), `test_ac10` (empty stdout) |
