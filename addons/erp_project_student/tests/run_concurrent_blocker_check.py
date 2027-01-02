import threading
import traceback
import uuid

from odoo import api, SUPERUSER_ID
from odoo.exceptions import UserError


DB_NAME = "CNPM_Project_Test_Auto"

# Script này chỉ chạy bên trong Odoo Shell.
registry = env.registry


def error_info(error):
    """Collect error details, including PostgreSQL SQLSTATE."""
    return {
        "type": type(error).__name__,
        "message": str(error),
        "sqlstate": (
            getattr(error, "pgcode", None)
            or getattr(
                getattr(error, "__cause__", None),
                "pgcode",
                None,
            )
        ),
    }


def main():
    if registry.db_name != DB_NAME:
        raise RuntimeError(
            "Sai database! Chi duoc chay tren "
            + DB_NAME
        )

    results = {}
    events = {
        "b_read": threading.Event(),
        "a_updated": threading.Event(),
        "b_ready": threading.Event(),
    }

    project_id = None
    task_id = None
    threads = []

    unique_name = "TEST-CONCURRENT-" + uuid.uuid4().hex[:8]

    def transaction_a():
        try:
            with registry.cursor() as cr:
                cr.execute("SET LOCAL lock_timeout = '5s'")
                cr.execute("SET LOCAL statement_timeout = '12s'")

                task_env = api.Environment(cr, SUPERUSER_ID, {})
                task = task_env["project.task"].browse(task_id)

                version = task.student_block_version

                if not events["b_read"].wait(timeout=5):
                    raise RuntimeError(
                        "Transaction B did not read version"
                    )

                task.action_update_student_blocker(
                    expected_version=version,
                    blocked=True,
                    reason="Transaction A update",
                )

                events["a_updated"].set()

                if not events["b_ready"].wait(timeout=5):
                    raise RuntimeError(
                        "Transaction B did not start update"
                    )

                cr.commit()
                results["A"] = "COMMITTED"

        except Exception as error:
            results["A"] = error_info(error)
            print("TRANSACTION A ERROR:")
            traceback.print_exc()
            events["a_updated"].set()

    def transaction_b():
        try:
            with registry.cursor() as cr:
                cr.execute("SET LOCAL lock_timeout = '5s'")
                cr.execute("SET LOCAL statement_timeout = '12s'")

                task_env = api.Environment(cr, SUPERUSER_ID, {})
                task = task_env["project.task"].browse(task_id)

                old_version = task.student_block_version
                events["b_read"].set()

                if not events["a_updated"].wait(timeout=5):
                    raise RuntimeError(
                        "Transaction A did not update"
                    )

                events["b_ready"].set()

                task.action_update_student_blocker(
                    expected_version=old_version,
                    blocked=True,
                    reason="Transaction B stale update",
                )

                cr.commit()
                results["B"] = "COMMITTED"

        except UserError as error:
            results["B"] = {
                "type": "VERSION_CONFLICT",
                "message": str(error),
            }

        except Exception as error:
            results["B"] = error_info(error)
            print("TRANSACTION B ERROR:")
            traceback.print_exc()

        finally:
            events["b_read"].set()
            events["b_ready"].set()

    try:
        # Prepare committed records for independent transactions.
        with registry.cursor() as cr:
            task_env = api.Environment(cr, SUPERUSER_ID, {})

            project = task_env["project.project"].create({
                "name": unique_name,
            })

            task = task_env["project.task"].create({
                "name": unique_name + "-TASK",
                "project_id": project.id,
            })

            project_id = project.id
            task_id = task.id

            cr.commit()

        thread_a = threading.Thread(
            target=transaction_a,
            name="blocker-transaction-a",
        )
        thread_b = threading.Thread(
            target=transaction_b,
            name="blocker-transaction-b",
        )

        threads = [thread_a, thread_b]

        for thread in threads:
            thread.start()

        for thread in threads:
            thread.join(timeout=20)

        if any(thread.is_alive() for thread in threads):
            print("INCONCLUSIVE: Thread timeout")
            return

        # Read final committed data in a fresh transaction.
        with registry.cursor() as cr:
            task_env = api.Environment(cr, SUPERUSER_ID, {})
            task = task_env["project.task"].browse(task_id)

            final_version = task.student_block_version
            final_reason = task.student_block_reason

            print("Transaction A:", results.get("A"))
            print("Transaction B:", results.get("B"))
            print("Final version:", final_version)
            print("Final reason:", final_reason)

            b_result = results.get("B")
            b_type = (
                b_result.get("type")
                if isinstance(b_result, dict)
                else b_result
            )

            b_sqlstate = (
                b_result.get("sqlstate")
                if isinstance(b_result, dict)
                else None
            )

            if (
                results.get("A") == "COMMITTED"
                and b_type in {
                    "VERSION_CONFLICT",
                    "SerializationFailure",
                }
                and (
                    b_type == "VERSION_CONFLICT"
                    or b_sqlstate == "40001"
                )
                and final_version == 1
                and final_reason == "Transaction A update"
            ):
                print("PASS: Concurrent update did not overwrite A")
            else:
                print("FAIL OR INCONCLUSIVE: Review results")

    finally:
        # Never clean up while a worker is still running.
        if any(thread.is_alive() for thread in threads):
            print(
                "CLEANUP SKIPPED: Worker still active. "
                "Inspect test records manually."
            )
        elif project_id:
            try:
                with registry.cursor() as cr:
                    task_env = api.Environment(
                        cr,
                        SUPERUSER_ID,
                        {},
                    )

                    project = task_env[
                        "project.project"
                    ].browse(project_id)

                    if project.exists():
                        project.unlink()

                    cr.commit()

                print("CLEANUP: COMPLETED")

            except Exception:
                print("CLEANUP: FAILED")
                traceback.print_exc()