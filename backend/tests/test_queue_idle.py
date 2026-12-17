from awards import job_queue


def test_empty_queue_does_not_lock_season(monkeypatch):
    def unexpected_lock(_db):
        raise AssertionError("Пустая очередь не должна блокировать сезон")

    monkeypatch.setattr(job_queue, "lock_season", unexpected_lock)
    assert job_queue.claim() is None
