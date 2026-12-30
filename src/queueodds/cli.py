"""The odds that a California grid connection request gets built."""

import argparse
import sys
import time
import zipfile

from . import __version__


def main(argv=None):
    parser = argparse.ArgumentParser(prog="queueodds", description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("demo", help="show the recorded test results and write a page, offline")
    p.add_argument("--out", default="demo/index.html")
    for name, text in (("rank", "score every waiting project, as CSV"), ("train", "tune, test and fit (needs the train extra)")):
        p = sub.add_parser(name, help=text)
        p.add_argument("--queue", required=True, help="publicqueuereport.xlsx from the California ISO")
        if name == "rank":
            p.add_argument("--utility", help="for example PGAE, SCE or SDGE")
            p.add_argument("--top", type=int)
    args = parser.parse_args(argv)
    try:
        if args.command == "demo":
            from . import demo

            start = time.time()
            print(demo.run(args.out))
            print(f"wrote {args.out} in {time.time() - start:.1f}s")
        elif args.command == "rank":
            from . import rank
            from .queue import read

            if args.top is not None and args.top < 1:
                raise ValueError("--top must be 1 or more")
            projects, day, _ = read(args.queue)
            print(f"queue as of {day}; chances cover the next five years", file=sys.stderr)
            rank.write(rank.rank(projects, day, args.utility, args.top), sys.stdout)
        else:
            from .train import run

            run(args.queue)
    except (zipfile.BadZipFile, KeyError):
        print("queueodds: that file is not an Excel workbook", file=sys.stderr)
        return 2
    except (ValueError, OSError) as e:
        print(f"queueodds: {e}", file=sys.stderr)
        return 2
    except Exception as e:
        if type(e).__name__ != "InvalidFileException":
            raise
        print("queueodds: that file is not an .xlsx workbook", file=sys.stderr)
        return 2
    return 0
