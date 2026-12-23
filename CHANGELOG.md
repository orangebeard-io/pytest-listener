# Changelog

## 0.6.0

* A run given with `ORANGEBEARD_TESTRUN_UUID` is only used while it is open. When it is already finished, or not known
  by Orangebeard, the results are reported to a new run, which has the attribute `replaces_run`. Before, they got lost.
  With pytest-xdist the main process decides this once for all workers.
* Requires orangebeard-client 2.14.0.

## 0.5.0

* Requires orangebeard-client 2.11.0: a personal access token (`obp_...`) with the `listener` scope can be used as
  access token. Listener tokens keep working until 1 April 2027.

## 0.4.0

* Parallel runs with pytest-xdist (`-n`) are reported: one test run for all workers.
* `ORANGEBEARD_TESTRUN_UUID` reports into a run that is started and finished outside pytest (`orangebeard-cli`), so
  that several CI jobs share one run. 0.3.1 ignored the setting.
* Requires orangebeard-client 2.10.0: `orangebeard-cli -x finish` also finishes the run when
  `ORANGEBEARD_TESTRUN_UUID` is set.

## 0.3.1

* Requires orangebeard-client 2.9.0: a tag in `ORANGEBEARD_ATTRIBUTES` (text without a colon, such as `smoke`) is now
  shown as a tag instead of a key with an empty value.
* The deprecated `ORANGEBEARD_TESTRUN_UUID` setting is ignored (it left the run unfinished). Announced runs are picked
  up by their test set name.

## 0.3.0

* Log messages containing Markdown (tables, bold text, headings, code fences, links) are sent in Markdown format.
  A failure message written in Markdown is also shown rendered, next to the traceback.
  Text like `<Locator ...>` is escaped in these messages, so rendering does not drop it as HTML.
* Fixed: captured stdout/stderr was logged again with every later phase (output of the test showed up twice).

## 0.2.0

**Test names of parametrized tests change** (Orangebeard history starts anew for the renamed tests).

* Ids you give (`ids=[...]`, an `ids` function, `pytest.param(id=...)`, scenario ids from `pytest_generate_tests`,
  fixture `ids`, the `pytest_make_parametrize_id` hook) are used in the test name, pytest style: `test_login[admin]`.
  pytest-playwright's browser is included: `test_login[chromium]`.
* ` - iteration #n` is only added where cases have no usable id (or duplicate ids). `n` no longer depends on how tests
  are selected, also not when selecting one case by node id.
* The real parameter values (`user='alice', retries=3`) are logged and added to the description instead of pytest's
  id. New ini option `orangebeard_log_parameters` (default `true`) switches that off.

## 0.1.1

* Parametrize ids are no longer part of the test name (long or changing data was rejected by Orangebeard and broke
  test history). The parameters are in the description (clipped to 2000 characters) and in full as a log entry.
* A function that runs more than once with different data is reported as `name - iteration #n` (n from 1, following
  the collection order, independent of -k/-m) so Orangebeard does not mistake the cases for retries.
* Suite, test and step names are clipped to Orangebeard's 1024 character limit, and all descriptions (test, step, run)
  to its 4096 character limit; the parameters stay visible even with a very long docstring.

## 0.1.0

* Initial release: suites/tests/steps, logs, attachments, pytest-playwright artifacts.
