# Contributing to iyi-web

Bug reports, fixes, documentation and ideas are welcome. For a security
problem, do not open an issue: see [SECURITY.md](SECURITY.md).

For anything that adds to or changes the API, open an issue first and say what
you want to write. A small fix or a documentation change can go straight to a
pull request.

## Set up

You need [iyi](https://iyi-lang.com) 0.22.0 or later, the oldest it supports
(CI also runs the latest). The library has no other dependency. Two optional
tools: `python3`, which regenerates the README's pictures
(`assets/build/*.py`), and `mkdocs-material` for the documentation site.

## Run the tests

Run the narrowest test that covers your change first:

```sh
iyi test iyi_web/router_test.iyi    # one file
iyi test iyi_web                    # the library's suite
iyi test cmd                        # the iyi-web command; builds each kind of new project
iyi test examples
```

The library's suite builds many programs at once and takes about a minute on
a 12-core machine, so run it alone, not beside other builds. A new behaviour
gets a test that fails without it.

## What CI checks

Six jobs run on every pull request:

- **test**: the three commands above on Ubuntu with iyi 0.22.0 and the latest,
  and on Windows with the latest;
- **docs**: `pip install mkdocs-material && mkdocs build --strict`, so a page
  that is not in the nav, or a link that does not resolve, fails;
- **surface**: `iyi mod release`, which says what the exported surface did
  since the last tag, and so what the next version has to be
  ([Stability](docs/stability.md));
- **bench**: the benchmarks in `bench/` run against the base branch and the
  pull request on one runner; a microbenchmark fails the job when its median
  is more than 30% slower and every round is slower
  ([Benchmarks](docs/benchmarks.md)).

## Making a change

- One commit per theme. The subject is an imperative sentence about the
  change (`Hand std/http max_request_body_size as its max_body`), with no
  prefix; the body says why, and what you ran to check it.
- A change a user can see goes under `## [Unreleased]` in
  [CHANGELOG.md](CHANGELOG.md). A behaviour change that no compiler can see
  goes under `Upgrading from X.Y`, as [Stability](docs/stability.md) says.
- Say in the documentation only what you ran. Numbers come from a run, with
  its date and iyi version.
- `assets/*.svg` are generated: change `assets/build/*.py` and run them.
- Raw memory is the exception, not the tool: `String#byte_at`,
  `String.new(Array(UInt8))` and `Bytes` cover reading and building bytes,
  and a new `@[Unsafe]` module needs a reason that the compiler's checked
  spelling cannot give (SPEC.md III.13). Today only `iyi_web/server` and
  `iyi_web/mask` have the mark.
- A change on a hot path (routing, parsing, the chain, WebSocket frames) comes
  with a `bench/micro.iyi` comparison against master.

Pull requests are merged with a merge commit once CI is green.

## Where things are

| | |
|---|---|
| `iyi_web/` | the library, each module beside its `_test.iyi` |
| `cmd/` | the `iyi-web` command: `new` and `dev` |
| `examples/` | small programs, each on one topic |
| `docs/` | the guide, built into the site by `mkdocs.yml` |
| `bench/` | microbenchmarks, a load test, and the comparison with other frameworks |
| `assets/` | the logo, banner and README pictures, and what draws them |
