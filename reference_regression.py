"""Explicit pytest suite using the original default CSV and CLI paths."""
import pytest

from test_model import posterior, test_data, test_fit_workflow


@pytest.fixture
def input_csv():
    """Leave the model's default reference path in effect."""
    return None
