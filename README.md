# dist-lease-manager

SQLite-backed distributed lease coordinator with TTL renewal and monotonically increasing fencing tokens. A Python package for distributed systems, queues, and resilience that runs locally, with a test suite designed to pass completely offline.

## Problem

Leader leases across processes need fencing: a paused holder must not write after losing the lease. This manager stores leases in SQLite and issues ever-increasing tokens so storage can reject stale holders.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Acquire a lease:

```bash
dist-lease-manager acquire --db leases.db --name leader --owner n1 --json
```

3. Validate before writing:

```bash
dist-lease-manager validate --db leases.db --name leader --token 1
```

## Architecture

Two tables: `leases` (current holder/expiry) and `fencing` (next token per name, never reused). Acquisition fails while an unexpired lease is held by another owner; after expiry the next acquirer gets a strictly larger token.

## Usage

```python
from dist_lease_manager import LeaseManager

manager = LeaseManager("leases.db")
lease = manager.acquire("leader", "n1", ttl_seconds=30)
```

CLI commands: `acquire`, `renew`, `release`, `validate`, and `show`, each with `--db` and `--name` (plus command-specific `--owner`/`--token`/`--ttl`).

## License

Apache-2.0. See [LICENSE](LICENSE).
