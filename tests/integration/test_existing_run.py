"""Several processes reporting into one run that is started and finished outside pytest (orangebeard-cli)."""
import subprocess
import sys

import pytest

RUN = '44444444-4444-4444-4444-444444444444'

TESTS = '''
    import logging

    def test_a():
        logging.getLogger("x").info("from a")

    def test_b():
        pass
'''


def test_tests_are_reported_into_the_given_run_without_starting_or_finishing_it(pytester, server, monkeypatch):
    monkeypatch.setenv('ORANGEBEARD_TESTRUN_UUID', RUN)
    pytester.makepyfile(TESTS)
    pytester.runpytest_subprocess().assert_outcomes(passed=2)

    assert not server.of('/test-run/start')
    assert not server.of('/test-run/finish')
    starts = server.of('/test/start')
    assert [r['body']['testName'] for r in starts] == ['test_a', 'test_b']
    assert {r['body']['testRunUUID'] for r in starts} == {RUN}
    assert {r['body']['testRunUUID'] for r in server.of('/suite/start')} == {RUN}
    # everything is sent before the process ends, so the run can be finished right after it
    assert len(server.of('/test/finish/')) == 2
    assert 'from a' in str([r['body'] for r in server.of('/log')])


def test_the_cli_finishes_the_run_with_the_variable_still_set(server, monkeypatch, tmp_path):
    """A CI job often exports the variable for all its commands, including the final `orangebeard-cli -x finish`."""
    monkeypatch.setenv('ORANGEBEARD_TESTRUN_UUID', RUN)
    done = subprocess.run([sys.executable, '-m', 'orangebeard.Cli', '-x', 'finish', '-id', RUN], cwd=tmp_path,
                          capture_output=True, text=True, timeout=60)

    assert done.returncode == 0, done.stderr
    assert len(server.of('/test-run/finish', RUN)) == 1


def test_a_value_that_is_no_uuid_switches_reporting_off_with_a_warning(pytester, server, monkeypatch):
    monkeypatch.setenv('ORANGEBEARD_TESTRUN_UUID', 'None')  # what a failed `orangebeard-cli -x start` prints
    pytester.makepyfile(TESTS)
    result = pytester.runpytest_subprocess()
    result.assert_outcomes(passed=2, warnings=1)
    result.stdout.fnmatch_lines(['*ORANGEBEARD_TESTRUN_UUID*None*'])
    assert not server.requests


def test_a_value_that_is_no_uuid_is_an_error_when_reporting_is_forced(pytester, server, monkeypatch):
    monkeypatch.setenv('ORANGEBEARD_TESTRUN_UUID', 'None')
    pytester.makepyfile(TESTS)
    result = pytester.runpytest_subprocess('--orangebeard')
    assert result.ret != 0
    result.stderr.fnmatch_lines(['*ORANGEBEARD_TESTRUN_UUID*'])
    assert not server.requests


@pytest.mark.parametrize('state', ['FINISHED', 'PROCESSED', 'UNKNOWN'])
def test_a_run_that_is_not_open_is_replaced_by_a_new_one(pytester, server, monkeypatch, state):
    server.run_states = [state]
    monkeypatch.setenv('ORANGEBEARD_TESTRUN_UUID', RUN)
    monkeypatch.setenv('ORANGEBEARD_ATTRIBUTES', 'smoke')
    pytester.makepyfile(TESTS)
    result = pytester.runpytest_subprocess()
    result.assert_outcomes(passed=2)

    [start] = server.of('/test-run/start')
    [finish] = server.of('/test-run/finish/')
    assert [(a.get('key'), a['value']) for a in start['body']['attributes']] == [(None, 'smoke'), ('replaces_run', RUN)]
    assert {r['body']['testRunUUID'] for r in server.of('/test/start')} == {start['response']}
    assert finish['path'].endswith(start['response'])
    result.stdout.fnmatch_lines([f'*Orangebeard: problem while reporting*{RUN}*{state}*new run*'])


def test_a_run_that_is_only_known_at_the_second_look_is_joined(pytester, server, monkeypatch):
    server.run_states = ['UNKNOWN', 'RUNNING']
    monkeypatch.setenv('ORANGEBEARD_TESTRUN_UUID', RUN)
    pytester.makepyfile(TESTS)
    result = pytester.runpytest_subprocess()
    assert not server.of('/test-run/start')
    assert {r['body']['testRunUUID'] for r in server.of('/test/start')} == {RUN}
    assert 'problem while reporting' not in result.stdout.str()


def test_without_a_usable_answer_the_run_is_joined_with_a_warning(pytester, server, monkeypatch):
    server.run_states = [None]  # an Orangebeard that cannot answer the question yet
    monkeypatch.setenv('ORANGEBEARD_TESTRUN_UUID', RUN)
    pytester.makepyfile(TESTS)
    result = pytester.runpytest_subprocess()
    assert not server.of('/test-run/start') and not server.of('/test-run/finish')
    assert {r['body']['testRunUUID'] for r in server.of('/test/start')} == {RUN}
    result.stdout.fnmatch_lines([f'*Orangebeard: problem while reporting*could not check*{RUN}*'])
