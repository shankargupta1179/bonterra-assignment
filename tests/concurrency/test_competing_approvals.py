"""AC-13: two approvals compete for a fund that can cover only one (SPEC 3.4)."""

import multiprocessing
import threading
import time
from contextlib import contextmanager

from bridge.domain.service import Service
from bridge.errors import DomainError
from bridge.storage import database, seed
from conftest import World


def _approve(db_path, request_id, before_write=None) -> str:
    service = Service(db_path, "cb_manager", before_approve_write=before_write)
    try:
        service.call("approve_request", {"request_id": request_id})
        return "OK"
    except DomainError as error:
        return error.code


def _worker(db_path, request_id, barrier, results):
    barrier.wait()
    # The sleep holds the gap between check and write open, so a missing lock would show.
    results.put(_approve(db_path, request_id, before_write=lambda: time.sleep(0.05)))


def _two_requests(world):
    return [world.create("300.00", "fund_cb_transit") for _ in range(2)]


def test_ac13_two_processes_twenty_runs(tmp_path):
    context = multiprocessing.get_context("spawn")
    for run in range(20):
        path = tmp_path / f"run{run}.db"
        seed.reset(path)
        world = World(path)
        barrier, results = context.Barrier(2), context.Queue()
        processes = [context.Process(target=_worker, args=(path, request_id, barrier, results))
                     for request_id in _two_requests(world)]
        for process in processes:
            process.start()
        outcomes = sorted(results.get(timeout=30) for _ in processes)
        for process in processes:
            process.join(timeout=30)
        assert outcomes == ["INSUFFICIENT_FUNDS", "OK"], f"run {run}"
        assert world.balance("fund_cb_transit")["available"] == "200.00"


def test_second_approval_waits_for_the_first(world):
    first, second = _two_requests(world)
    checked, release, results = threading.Event(), threading.Event(), {}

    def pause():
        checked.set()
        release.wait(timeout=10)

    holder = threading.Thread(target=lambda: results.update(a=_approve(world.db_path, first, pause)))
    holder.start()
    assert checked.wait(timeout=10)
    waiter = threading.Thread(target=lambda: results.update(b=_approve(world.db_path, second)))
    waiter.start()
    waiter.join(timeout=0.5)
    assert waiter.is_alive(), "second approval should be blocked on the write lock"
    release.set()
    holder.join(timeout=10)
    waiter.join(timeout=10)
    assert results == {"a": "OK", "b": "INSUFFICIENT_FUNDS"}


def test_negative_control_without_transaction_overspends(world, monkeypatch):
    """Proves the tests above can detect the fault: remove the lock and the fund goes negative."""

    @contextmanager
    def no_transaction(path, *, write):
        db = database.connect(path)
        try:
            yield db
        finally:
            db.close()

    requests = _two_requests(world)
    monkeypatch.setattr(database, "transaction", no_transaction)
    both_checked, results = threading.Barrier(2), []
    threads = [threading.Thread(target=lambda r=r: results.append(
        _approve(world.db_path, r, lambda: both_checked.wait(timeout=10)))) for r in requests]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=20)
    monkeypatch.undo()

    assert results == ["OK", "OK"]
    approved = world.cb_case.call("list_requests", {"status": "approved"})["requests"]
    assert len(approved) == 2  # 600.00 committed against a 500.00 fund


def test_lock_timeout_reports_busy(world, monkeypatch):
    request_id = world.create()
    monkeypatch.setattr(database, "BUSY_TIMEOUT_SECONDS", 0.1)
    blocker = database.connect(world.db_path)
    blocker.execute("BEGIN IMMEDIATE")
    try:
        assert _approve(world.db_path, request_id) == "BUSY"
    finally:
        blocker.execute("ROLLBACK")
        blocker.close()
    assert _approve(world.db_path, request_id) == "OK"
