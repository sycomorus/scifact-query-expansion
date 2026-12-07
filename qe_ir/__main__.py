import argparse
from .data import download


def main():
    parser = argparse.ArgumentParser(description="SciFact query expansion experiments")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("download", help="Download and checksum official dataset")
    p.add_argument("--data-root", default="data")
    args, remaining = parser.parse_known_args()
    if args.command == "download":
        if remaining:
            parser.error(f"Unknown arguments: {remaining}")
        download(args.data_root)


if __name__ == "__main__":
    main()
