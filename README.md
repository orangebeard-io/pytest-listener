# orangebeard-pytest

[Orangebeard](https://orangebeard.io) reporting plugin for [pytest](https://pytest.org), including
[pytest-playwright](https://github.com/microsoft/playwright-pytest).

* Suites, tests and steps: directories, modules and classes become nested suites; every test has `setup`, `call` and
  `teardown` steps, fixtures become sub steps, and you can add your own nested steps.
* Logs: `logging` records, captured stdout/stderr, failure details, skip and xfail reasons.
* Attachments: anything you attach, plus the screenshots, traces and videos pytest-playwright produces.
* Parallel runs: pytest-xdist, or several CI jobs sharing one test run (see [Parallel execution](#parallel-execution)).
* Never gets in the way: when Orangebeard is not configured the plugin does nothing, and reporting problems never
  fail your tests.

## Install

```shell
pip install orangebeard-pytest
```

It needs Python 3.10 or newer and pytest 7.4 or newer. pytest picks the plugin up automatically (entry point
`pytest11`).

## Configure

Configuration is shared with the other Orangebeard listeners. Environment variables or an `orangebeard.json`
(searched from the pytest rootdir upwards):

```json
{
  "endpoint": "https://app.orangebeard.io/{your-organization}",
  "token": "obp_YOUR_TOKEN",
  "project": "my-project",
  "testset": "nightly",
  "description": "Nightly regression",
  "attributes": [{"key": "env", "value": "acceptance"}, {"value": "smoke"}]
}
```

`token` is a personal access token with the `listener` scope, granted for your organization and project. The older
listener token (UUID) still works, but is deprecated and stops working on 1 April 2027.

| Setting          | Environment variable    | pytest option / ini                       |
|------------------|-------------------------|-------------------------------------------|
| Endpoint         | `ORANGEBEARD_ENDPOINT`  | `--ob-endpoint`                           |
| Access token     | `ORANGEBEARD_TOKEN`     | (environment or `orangebeard.json` only)  |
| Project          | `ORANGEBEARD_PROJECT`   | `--ob-project`, `orangebeard_project`     |
| Test set         | `ORANGEBEARD_TESTSET`   | `--ob-testset`, `orangebeard_testset`     |
| Description      | `ORANGEBEARD_DESCRIPTION` | `--ob-description`, `orangebeard_description` |
| Attributes       | `ORANGEBEARD_ATTRIBUTES` (`key:value;tag`) | `--ob-attribute key:value` (repeatable) |
| Reference URL    | `ORANGEBEARD_REFERENCE_URL` (or `referenceUrl` in the file) | (added to the run as attribute `reference_url`) |
| Existing run     | `ORANGEBEARD_TESTRUN_UUID` | see [Several runners](#several-runners-ci-jobs) |

Precedence: command line, then ini file, then environment / `orangebeard.json`. Attributes from the file, the
environment and the command line are combined. The test set defaults to the name of the rootdir. Reporting is active as soon as endpoint, token and project are known. When a run was announced for the
same test set, it is started and reported into; nothing needs to be configured for that.

Other options:

| Option                                  | Meaning                                                           |
|-----------------------------------------|-------------------------------------------------------------------|
| `--orangebeard`                         | Fail with a clear error when the configuration is incomplete      |
| `--ob-no-report`                        | Switch reporting off                                              |
| `orangebeard_log_level` (default INFO)  | Minimum `logging` level that is reported                          |
| `orangebeard_report_fixtures`           | `user` (default), `all` or `none`: fixtures reported as steps      |
| `orangebeard_max_attachment_mb` (50)    | Larger attachments are skipped (with a warning log)               |
| `orangebeard_watch_dirs`                | Extra directories; files a test creates there are attached (not with [several workers](#one-runner-pytest-xdist)) |
| `orangebeard_log_parameters` (true)     | Send test parameter values (see [Parametrized tests](#parametrized-tests)) |

## Steps, logs and attachments in your tests

```python
import orangebeard_pytest as ob

def test_checkout(page):
    with ob.step("Add item to cart"):
        page.click("#add")
        with ob.step("Verify badge"):
            assert page.inner_text("#badge") == "1"
    ob.log("cart looks fine", level="info")
    ob.attach(b"{...}", name="cart.json")        # bytes need a name
    ob.attach("reports/summary.html")            # or a path

@ob.step("Log in")                               # also usable as a decorator
def login(page): ...
```

The same functions are available through the `orangebeard` fixture. Outside an Orangebeard run they do nothing, so
your tests also work without the plugin configured.

## Parametrized tests

Orangebeard treats identically named tests as retries of one test, and a name that changes with the data breaks a
test's history. Test names therefore use the ids *you* give, and never raw test data:

| Parametrization                                             | Reported as                                     |
|-------------------------------------------------------------|-------------------------------------------------|
| `ids=["admin", "guest"]`, `pytest.param(..., id="admin")`   | `test_login[admin]`, `test_login[guest]`        |
| an `ids=` function, `pytest_make_parametrize_id`, scenario ids, fixture `ids` | `test_login[<id>]`            |
| no ids, several cases                                       | `test_login - iteration #1`, `... #2`           |
| ids for one `parametrize`, none for another one             | `test_login[admin] - iteration #2`              |
| duplicate ids                                               | `test_login[admin] - iteration #1`, `... #2`    |
| pytest-playwright (the browser is a parameter)              | `test_login[chromium]`, `test_login[chromium-admin]` |
| no ids, a single case                                       | `test_login`                                    |

* See [pytest's documentation](https://docs.pytest.org/en/stable/example/parametrize.html#different-options-for-test-ids)
  for the ways to set ids. Ids longer than 100 characters are treated as data and not used.
* `n` is the position of the case among all combinations, so it does not depend on `-k`, `-m` or node-id selection.
* The parameter **values** (`user='alice', retries=3`) are logged in full and added to the description (clipped to
  2000 characters). **This includes anything secret you pass as a parameter**; set
  `orangebeard_log_parameters = false` to send only pytest's id.
* Orangebeard's limits are respected: names are clipped to 1024 and descriptions to 4096 characters.

## Markdown in logs

Log messages that contain Markdown are sent as Markdown, so Orangebeard renders them; everything else stays plain
text. This applies to `logging` records, captured stdout/stderr and `ob.log()`. Recognised are: tables, `**bold**`,
fenced code blocks, `##` (or deeper) headings, `[links](https://...)`, and a `#` heading combined with a list.
Constructs that often occur by accident (a single `#` line, plain lists, `**kwargs`, globs) are not enough. Captured
output is one message per phase, so plain lines printed next to Markdown are rendered as Markdown too.

Orangebeard would treat text like `<Locator ...>` in Markdown as HTML and drop it, so in these messages `<` is
escaped outside code. HTML such as `<br>` therefore shows as text. In unusual layouts (inline code spanning several
lines, indented code inside lists or quotes) a backslash can show up before `<`.

Tracebacks are always shown as a code block; when the failure message itself is Markdown it is also logged separately
and rendered.

## Playwright

Nothing to configure. Everything pytest-playwright writes to its `--output` directory while a test runs (screenshots,
`trace.zip`, videos) is attached to that test, honouring `--screenshot`, `--tracing` and `--video` (for parallel
runs see [Parallel execution](#parallel-execution)):

```shell
pytest --screenshot only-on-failure --tracing retain-on-failure --video retain-on-failure
```

Open a downloaded trace with `playwright show-trace trace.zip`.

## Parallel execution

### One runner (pytest-xdist)

`pytest -n 4` needs no extra configuration: the main process starts the test run, every worker reports its tests into
it, and the run is finished when all workers are done.

* A suite whose tests are spread over workers is created by each of them; Orangebeard's result tree shows it once.
* With more than one worker the output directories are shared, so a new file cannot be traced to a test. Only the
  files in a test's own pytest-playwright folder (the `output_path` fixture) are attached; other files there and
  `orangebeard_watch_dirs` are ignored. Use `ob.attach()` for those.

### Several runners (CI jobs)

When separate jobs (shards, a job per browser, other test tools) should report into one run, start and finish that run
outside pytest with `orangebeard-cli`, which is installed with the plugin:

```shell
# once, before the test jobs (endpoint, token and project come from the environment or orangebeard.json)
run=$(orangebeard-cli -x start -s "nightly")

# in every test job
ORANGEBEARD_TESTRUN_UUID=$run pytest tests/shard1

# once, after all test jobs, also when tests failed
orangebeard-cli -x finish -id "$run"
```

* With `ORANGEBEARD_TESTRUN_UUID` set, the plugin reports into that run and neither starts nor finishes it. The test
  set, description and run attributes are the ones given to `orangebeard-cli -x start`.
* The run has to be open. When Orangebeard says it is finished or unknown (for example because the variable was left
  behind by an earlier pipeline), pytest starts and finishes a run of its own, with the attribute `replaces_run`, and
  says so in the terminal summary. So set the variable per pipeline run, never machine-wide.
* The jobs can use `-n` as well.
* Tests need different names in different jobs. Two jobs running the same test (for example on two Python versions)
  report it under one name, which Orangebeard sees as a retry. The browser of pytest-playwright is part of the name.
* A value that is not a UUID (for example because `start` failed) switches reporting off with a warning;
  `--orangebeard` makes it an error.

## How it is reported

```
suite  tests            (directory)
 └ suite  test_cart.py  (module)
    └ suite  TestCart   (class)
       └ test  test_checkout[chromium]
          ├ step  setup
          │  └ step  fixture: my_database
          ├ step  call
          │  └ step  Add item to cart
          │     └ step  Verify badge
          └ step  teardown
```

A test fails on any setup error, test failure, teardown error or strict xpass. Skipped and xfailed tests are
`SKIPPED`. A test's docstring becomes its description, and its markers become tags (except pytest's `parametrize`,
`skip`, `skipif`, `xfail`, `usefixtures` and `filterwarnings`).

## Limitations

* Fixture finalizers are not reported as separate steps; their output ends up in the `teardown` step.
* While a phase runs the root logger level is lowered to `orangebeard_log_level` so records reach the reporter.

## Development

```shell
pip install -e ".[test]"
python -m pytest
```

The Playwright tests need a browser: `playwright install chromium`.

The suite reports itself to Orangebeard (`orangebeard.json`: project `listeners`) when `ORANGEBEARD_TOKEN` is set,
locally via a git-ignored `.env` (see `.env.example`), in GitHub Actions via the `ORANGEBEARD_TOKEN` secret.
Without a token nothing is reported.

## License

Apache-2.0
