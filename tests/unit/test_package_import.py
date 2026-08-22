"""Basic package import validation test for AURA."""

import aura


def test_package_import():
    """Verify that the aura package imports cleanly and defines version."""
    assert aura.__version__ == "0.1.0"
