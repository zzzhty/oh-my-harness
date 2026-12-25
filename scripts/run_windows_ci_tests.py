"""Partition the existing content suite and report per-test timing in Windows CI."""

import argparse
from time import perf_counter
import unittest


class TimingResult(unittest.TextTestResult):
    def startTest(self, test):  # noqa: N802 - unittest hook
        self.started = perf_counter()
        self.stream.writeln(f"START {test.id()}")
        self.stream.flush()
        super().startTest(test)

    def stopTest(self, test):  # noqa: N802 - unittest hook
        self.stream.writeln(f"END {test.id()} ({perf_counter() - self.started:.2f}s)")
        super().stopTest(test)


def cases(suite):
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from cases(test)
        else:
            yield test


def select(suite, partition):
    update = partition == "update-mode"
    return unittest.TestSuite(
        test
        for test in cases(suite)
        if (test.id().partition(".")[0] == "test_update_mode") == update
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("partition", choices=("content", "update-mode"))
    args = parser.parse_args()
    loader = unittest.TestLoader()
    suite = loader.discover("tests", pattern="test_*.py")
    if loader.errors:
        parser.exit(1, "\n".join(loader.errors) + "\n")
    selected = select(suite, args.partition)
    if not selected.countTestCases():
        parser.exit(1, f"No tests selected for {args.partition}\n")
    print(f"Selected {selected.countTestCases()} tests for {args.partition}", flush=True)
    result = unittest.TextTestRunner(verbosity=2, resultclass=TimingResult).run(selected)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
