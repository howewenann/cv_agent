"""Live JeV classifier regression tests (requires configured Clef/LM Studio endpoint).

Run: python -m pytest -v -s tests/test_jev_regression.py
"""

import pytest
from langchain_core.messages import HumanMessage

from config import config
from middleware.jev_guard import JeVGuardMiddleware
from models import typesafe_classifier

try:
    from tests.jev_cases import CASES
except ModuleNotFoundError:
    from jev_cases import CASES


@pytest.fixture(scope='module')
def jev():
    return JeVGuardMiddleware(
        typesafe_classifier=typesafe_classifier,
        threshold=config.jev_threshold,
        debug=config.debug,
    )


@pytest.mark.parametrize('case_id, message, expected_block', CASES, ids=[case[0] for case in CASES])
def test_jev_classifier_regression(jev, case_id, message, expected_block):
    result = jev.before_agent(
        state={'messages': [HumanMessage(content=message)]},
        runtime=None,
    )
    # actual_block == True if blocked
    actual_block = result is not None and result.get('jump_to') == 'end'
    assert actual_block == expected_block, (
        f'{case_id}: expected {"BLOCK" if expected_block else "ALLOW"}, '
        f'got {"BLOCK" if actual_block else "ALLOW"}; message={message!r}'
    )
