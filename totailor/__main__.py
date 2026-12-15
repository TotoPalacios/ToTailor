"""Allow `python -m totailor` execution."""

from totailor.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
