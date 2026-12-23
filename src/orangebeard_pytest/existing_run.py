"""A run given with ORANGEBEARD_TESTRUN_UUID may already be finished, for example when the variable was left behind.

Results that are reported to such a run get lost, so Orangebeard is asked first.
"""
import copy
import time
from typing import Optional

from orangebeard.entity.Attribute import Attribute
from orangebeard.entity.TestRunState import TestRunState

SECOND_LOOK_DELAY = 2.0  # seconds; a run that was started just now may not be known yet


def replace_when_closed(create_client, settings) -> Optional[str]:
    """Makes settings start a new run when the given one is not open. Returns what the user should know, if anything."""
    params = settings.params
    run_uuid = params.testrun_uuid
    if not run_uuid:
        return None
    # a client that is given a run never finishes it, so this question needs a client of its own
    own_params = copy.copy(params)
    own_params.testrun_uuid = None
    client = create_client(own_params, settings)
    try:
        state = client.get_test_run_state(run_uuid)
        if state == TestRunState.UNKNOWN:
            time.sleep(SECOND_LOOK_DELAY)
            state = client.get_test_run_state(run_uuid)
    finally:
        client.close()
    if state == TestRunState.RUNNING:
        return None
    if state is None:
        return f'could not check whether test run {run_uuid} is still open; the results are reported to it anyway'
    params.testrun_uuid = None
    params.attributes = [*(params.attributes or []), Attribute('replaces_run', run_uuid)]
    return f'test run {run_uuid} is not open ({state.value}); the results are reported to a new run'
