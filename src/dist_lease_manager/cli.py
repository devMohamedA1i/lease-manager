"""CLI for dist-lease-manager."""

from __future__ import annotations

import argparse
import json

from . import __version__
from .core import LeaseManager


def build_parser():
    p = argparse.ArgumentParser(
        prog="dist-lease-manager", description="Coordinate distributed leases in SQLite."
    )
    sub = p.add_subparsers(dest="command", required=True)
    for cmd_name in ("acquire", "renew", "release", "validate", "show"):
        cmd = sub.add_parser(cmd_name)
        cmd.add_argument("--db", required=True)
        cmd.add_argument("--name", required=True)
        if cmd_name in {"acquire", "renew", "release"}:
            cmd.add_argument("--owner", required=True)
        if cmd_name in {"renew", "release", "validate"}:
            cmd.add_argument("--token", type=int, required=True)
        if cmd_name in {"acquire", "renew"}:
            cmd.add_argument("--ttl", type=float, default=30)
        cmd.add_argument("--json", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    manager = LeaseManager(args.db)
    try:
        if args.command == "acquire":
            result = manager.acquire(args.name, args.owner, ttl_seconds=args.ttl)
            print(
                json.dumps(result, indent=2)
                if args.json
                else (f"acquired token={result['token']}" if result else "held by another owner")
            )
            return 0 if result else 1
        if args.command == "renew":
            ok = manager.renew(args.name, args.owner, args.token, args.ttl)
        elif args.command == "release":
            ok = manager.release(args.name, args.owner, args.token)
        elif args.command == "validate":
            ok = manager.validate(args.name, args.token)
        else:
            result = manager.current(args.name)
            print(json.dumps(result, indent=2) if args.json else result)
            return 0 if result else 1
        print(json.dumps({"ok": ok}) if args.json else f"ok={ok}")
        return 0 if ok else 1
    finally:
        manager.close()


if __name__ == "__main__":
    raise SystemExit(main())
