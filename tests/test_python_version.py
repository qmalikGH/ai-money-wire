import sys

# The oldest Python version the project runs on.
# Cloud sessions have 3.13, the workflow on GitHub uses 3.14.
MINIMUM_VERSION = (99, 0)


def test_python_version():
    assert sys.version_info >= MINIMUM_VERSION
