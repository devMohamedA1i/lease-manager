from dist_lease_manager import LeaseManager
from dist_lease_manager.cli import main


def test_acquire_conflict_and_fencing(tmp_path):
    manager = LeaseManager(tmp_path / "leases.db")
    first = manager.acquire("leader", "n1", ttl_seconds=30, now=1000)
    assert first["token"] == 1
    blocked = manager.acquire("leader", "n2", ttl_seconds=30, now=1001)
    assert blocked is None
    assert manager.validate("leader", 1, now=1002)
    assert not manager.validate("leader", 99, now=1002)
    second = manager.acquire("leader", "n2", ttl_seconds=30, now=2000)
    assert second["token"] == 2
    assert not manager.validate("leader", 1, now=2001)
    assert manager.validate("leader", 2, now=2001)
    manager.close()


def test_renew_release(tmp_path):
    manager = LeaseManager(tmp_path / "leases.db")
    lease = manager.acquire("job", "w1", ttl_seconds=10, now=0)
    assert manager.renew("job", "w1", lease["token"], ttl_seconds=10, now=5)
    assert not manager.renew("job", "w2", lease["token"], ttl_seconds=10, now=6)
    assert manager.release("job", "w1", lease["token"])
    assert manager.current("job", now=6) is None
    manager.close()


def test_cli(tmp_path, capsys):
    db = str(tmp_path / "leases.db")
    assert main(["acquire", "--db", db, "--name", "l", "--owner", "n1", "--json"]) == 0
    assert '"token": 1' in capsys.readouterr().out
    assert main(["acquire", "--db", db, "--name", "l", "--owner", "n2"]) == 1
