"""--shard i/n runs one of n equal shares of the tests, so that CI can spread them over runners."""

import pytest


def pytest_addoption(parser):
    parser.addoption("--shard", default="1/1", help="run share i of n, as i/n")


def pytest_collection_modifyitems(config, items):
    index, count = (int(part) for part in config.getoption("--shard").split("/"))
    if not 1 <= index <= count:
        raise pytest.UsageError(f"no shard {index}/{count}")
    # Every n-th test, so that the slow ones of one file land in different shares.
    mine = items[index - 1 :: count]
    if count > 1:
        config.hook.pytest_deselected(items=[item for item in items if item not in mine])
        items[:] = mine
