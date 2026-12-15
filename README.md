<p align="center">
  <img src="assets/banner.svg" alt="iyi-web: Web, but iyi." width="920">
</p>

<p align="center">
  <b>Kemal's three-line DSL. FastAPI's typed routes and OpenAPI. Every core, one native binary.<br>
  And a compiler that refuses to build a data race.</b>
</p>

<p align="center">
  <a href="https://github.com/sdogruyol/iyi-web/actions/workflows/ci.yml?query=branch%3Amaster"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/sdogruyol/iyi-web/ci.yml?branch=master&style=flat-square&label=CI"></a>
  <a href="https://github.com/sdogruyol/iyi-web/releases/latest"><img alt="Release" src="https://img.shields.io/github/v/release/sdogruyol/iyi-web?style=flat-square&color=E2313D"></a>
  <a href="https://iyi-lang.com"><img alt="iyi 0.22+" src="https://img.shields.io/badge/built%20with-iyi%200.22%2B-E2313D?style=flat-square"></a>
  <img alt="Linux and Windows, tested on every push" src="https://img.shields.io/badge/Linux%20%C2%B7%20Windows-tested%20on%20every%20push-555?style=flat-square">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/github/license/sdogruyol/iyi-web?style=flat-square"></a>
  <a href="https://github.com/sdogruyol/iyi-web/stargazers"><img alt="Stars" src="https://img.shields.io/github/stars/sdogruyol/iyi-web?style=flat-square&label=%E2%98%85&color=gold"></a>
</p>

<p align="center">
  <a href="#hello-world">Hello, world</a> ·
  <a href="#the-compiler-is-on-your-side">Safety</a> ·
  <a href="#typed-routes-validated-and-documented">Typed routes</a> ·
  <a href="#fast-and-honest-about-it">Speed</a> ·
  <a href="#whats-in-the-box">Features</a> ·
  <a href="#how-it-compares">Compare</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="docs/index.md">Docs</a>
</p>

<br>

<table>
  <tr>
    <td width="33%" valign="top">
      <h3>🛡️ Races don't compile</h3>
      <p>Every request runs on whichever core is free, and the compiler checks each block you register. A route that touches a bare <code>Array</code> from several threads <b>does not build</b>, and the error names the variable and the two ways out.</p>
    </td>
    <td width="33%" valign="top">
      <h3>🧾 Typed and documented</h3>
      <p>A route declares what it reads (path, query, headers, JSON body) and what it answers. iyi-web validates it before your block runs, answers <code>400</code>/<code>415</code>/<code>422</code> naming each bad field, and writes the OpenAPI 3.1 document and Swagger UI from the same declarations.</p>
    </td>
    <td width="33%" valign="top">
      <h3>🔋 Batteries included</h3>
      <p>JWT, OAuth2 and API-key auth, sessions and CSRF, templates that escape by default, rate limiting, Prometheus metrics, tracing, background tasks, an in-process test harness, and a CLI that scaffolds a project and rebuilds it on every save.</p>
    </td>
  </tr>
  <tr>
    <td width="33%" valign="top">
      <h3>⚡ Every core, one process</h3>
      <p>No worker processes, no cluster. One native binary serves every core, and <a href="docs/state.md"><code>Store</code></a> is how state is shared between them: one lock, checked by the compiler.</p>
    </td>
    <td width="33%" valign="top">
      <h3>🌐 The modern wire</h3>
      <p>HTTP/2 beside HTTP/1.1 on one port, TLS 1.3 and 1.2 with mutual TLS, Let's Encrypt certificates, WebSockets, server-sent events, zstd and gzip, streamed uploads, graceful shutdown.</p>
    </td>
    <td width="33%" valign="top">
      <h3>📦 One native binary</h3>
      <p><code>iyi build --release</code> compiles routes, templates and the docs page into a program that starts at once. Nothing to install next to it, no runtime to match.</p>
    </td>
  </tr>
</table>

## Hello, world

```iyi
module app

import web/iyi_web/dsl::*

get "/" do |env|
  "Hello, world!"
end

run
```

```sh
iyi run app.iyi        # http://localhost:3000
```

It began as a port of [Kemal](https://kemalcr.com) and kept its DSL, so if you know Kemal you know this. [How the two differ](iyi-web-vs-kemal.md).

<br>

<p align="center">
  <img src="assets/demo.svg" alt="A terminal: iyi-web new shop --api, iyi test, a release build, then curl against it. A note is created; an empty title and a word where a number goes are answered 422 naming the field; the server logs each request with its id." width="860">
</p>

<p align="center"><sub>A real session: <code>iyi-web new</code>, a release build, and <code>curl</code>. Nothing here is mocked; <a href="assets/build/demo.py">how this was made</a>.</sub></p>

## The compiler is on your side

This is a route that counts visits in an array:

```iyi
visits = [] of String

get "/visit" do |env|
  visits << env.request.path
  visits.size.to_s
end
```

On a server that runs requests on every core, that is a data race. In many stacks it ships and fails under load. Here it does not build:

```text
In race.iyi:8:3

 8 | visits << env.request.path
     ^-----
Error: the block Dsl.get keeps, which may run on other threads captures `visits : Array(String)`,
which is not Share: Array(String)'s field @size is assigned in `append`. Put it behind a lock, a
`Mutex(Array(String))` (std/mutex), or pass `workers: 1` so the block runs on one thread
(SPEC.md III.4.4)
```

The fix is small, and the compiler checks that too:

```iyi
visits = ArrayStore(String).new

get "/visit" do |env|
  path = env.request.path
  visits.update { |all| all << path; all.size }.to_s
end
```

[Every core](docs/every-core.md) explains the rule, and [`Store`](docs/state.md) the way out.

## Typed routes, validated and documented

```iyi
import std/json::{serializable}
import web/iyi_web/dsl::*

struct Page
  getter limit : Int32 = 3
  getter tag : String?
  derive serializable
end

get "/users/:id/notes", path: Int32, query: Page, response: Array(String) do |env, id, page|
  (1..page.limit).map { |n| "note #{n} of user #{id}" + (page.tag ? " tagged #{page.tag}" : "") }
end

openapi("Notes API", "1.0.0")   # /openapi.json, and Swagger UI at /docs

run
```

```sh
$ curl 'localhost:3000/users/7/notes?tag=work'
["note 1 of user 7 tagged work","note 2 of user 7 tagged work","note 3 of user 7 tagged work"]

$ curl -H 'Accept: application/json' 'localhost:3000/users/7/notes?limit=many'
{"error":"invalid query parameters: limit must be an integer","fields":{"limit":"must be an integer"}}
```

`id` is an `Int32` and `page` is a `Page` by the time your block runs. A bad value never reaches it. Sign-in, dependencies and role checks work the same way: [Typed routes](docs/typed-routes.md), [OpenAPI](docs/openapi.md), [Dependencies and auth](docs/dependencies-and-auth.md).

## Fast, and honest about it

<p align="center">
  <img src="assets/benchmark.svg" alt="Requests per second on Linux for iyi-web, Go net/http, Express, Kemal and FastAPI on four endpoints: iyi-web is about 90% of Go and level with Express on the plain endpoints, three to four times Kemal and FastAPI, and second to Go on the database query." width="860">
</p>

iyi-web serves about 90% of Go's `net/http` on the plain endpoints, level with Express, and three to four times Kemal and FastAPI. Go leads on Linux, and on the database query. On a Windows virtual machine the order of iyi-web and Go was reversed. The numbers are from one machine, on the date and iyi version in the chart, and [Benchmarks](docs/benchmarks.md) has the setup, the Windows runs and what these numbers do not say. `bash bench/compare/run.sh` reproduces them on yours.

## What's in the box

<details open>
<summary><b>Routing and input</b></summary>

- Routes for `GET`, `POST`, `PUT`, `PATCH`, `DELETE`, `OPTIONS`, `HEAD` and `QUERY`, with named and wildcard segments, automatic `404` and `405`, and an error at startup for a route defined twice
- Typed routes: `path:`, `query:`, `headers:` and `body:` read into your own types, `response:` and `status:` for the answer
- URL, query, form, JSON and `multipart/form-data` parameters, uploads streamed to disk as they arrive
- Before and after filters, error pages per status and per error type, composable routers with `mount` and `namespace`

</details>

<details open>
<summary><b>APIs</b></summary>

- An OpenAPI 3.1 document and a Swagger UI page made from the routes
- Dependencies (`deps:`) resolved once per request before the route runs
- Bearer tokens, HS256 JWTs, API keys and OAuth2's password flow, each in the OpenAPI document as a security scheme

</details>

<details>
<summary><b>Pages</b></summary>

- Templates with layouts and partials, compiled into the program, escaping every value unless it is marked as markup
- Encrypted cookie sessions with secret rotation, and CSRF protection
- Static files with `ETag`, `304`, byte ranges, gzip and precompressed `.gz` copies, streamed from disk

</details>

<details>
<summary><b>Around requests</b></summary>

- Middleware as a class, for every request or a path prefix; `secure_defaults` for security headers and request ids in one line
- Response compression, CORS, form method override, basic authentication, per-client rate limiting
- `on_start` / `on_stop` hooks and background tasks that run after the response
- Prometheus metrics at `/metrics`, and W3C trace context tracing exported over OTLP/HTTP
- An in-process test harness: requests sent to a router without a socket

</details>

<details>
<summary><b>Transport</b></summary>

- HTTP/1.1 and HTTP/2 on one port (h2c, and h2 by ALPN over TLS), HTTPS and `wss://` on iyi's own TLS, mutual TLS, Let's Encrypt certificates
- WebSockets with an `Origin` check, server-sent events, streaming responses, request bodies streamed to the route
- Persistent connections, graceful shutdown on `INT` and `TERM`, timeouts for slow and idle clients, IPv4, IPv6 and unix sockets

</details>

<details>
<summary><b>Tooling</b></summary>

- `iyi-web new` writes a project (plain, `--api` or `--full`) whose test passes out of the box; `iyi-web dev` rebuilds and restarts it on every save
- A PostgreSQL example with a connection pool and migrations, and a benchmark against FastAPI, Express, Kemal and Go

</details>

## How it compares

| | iyi-web | Kemal | FastAPI | Express |
|---|:---:|:---:|:---:|:---:|
| A data race is a compile error | ✅ | ❌ | ❌ | ❌ |
| Typed path, query, header and JSON body | ✅ | ❌ | ✅ | ❌ |
| OpenAPI document and Swagger UI from the routes | ✅ | ❌ | ✅ | ⚠️ a package |
| Dependency injection | ✅ | ❌ | ✅ | ❌ |
| HTTP/2 | ✅ | ❌ | ⚠️ the server's | ⚠️ |
| WebSockets and SSE | ✅ | ✅ | ✅ | ⚠️ a package |
| Sessions and CSRF built in | ✅ | ⚠️ a shard | ❌ | ❌ |
| Every core from one process | ✅ | ✅ | ⚠️ worker processes | ⚠️ cluster |
| One native binary | ✅ | ✅ | ❌ | ❌ |
| Ecosystem | 🌱 young | modest | huge | huge |

The last row is the honest one: iyi is a young language, and iyi-web is a young framework. If you need a library for everything, FastAPI and Express have it. If you want the compiler to carry more of the weight, this is what iyi-web is for. [iyi-web compared with Kemal](iyi-web-vs-kemal.md) goes feature by feature.

## Quick start

You need [iyi](https://iyi-lang.com) 0.22.0 or later. The `iyi-web` command lives in this repository; build it once and put it on your `PATH`:

```sh
git clone https://github.com/sdogruyol/iyi-web && cd iyi-web
iyi build --release cmd/iyi_web.iyi -o bin/iyi-web
```

Then:

```sh
iyi-web new shop --api      # or --full for pages and assets; no flag for a plain app
cd shop
iyi test                    # the generated test passes
iyi-web dev                 # http://localhost:3000, rebuilds on every save
```

Or add it to a project you already have:

```sh
iyi get github.com/sdogruyol/iyi-web --as web
```

That writes one line to `iyi.mod`, and `web/iyi_web/...` then names iyi-web's modules:

```
require github.com/sdogruyol/iyi-web v0.10.0 as web
```

The [tutorial](docs/tutorial.md) takes a typed JSON API from `iyi-web new` to a release build, with validation, OpenAPI, JWT sign-in, tests and metrics.

## Documentation

The guide lives in [`docs/`](docs/index.md) and builds into a site with `mkdocs serve` (`pip install mkdocs-material`).

| | |
|---|---|
| Start | [Installation](docs/installation.md), [Tutorial](docs/tutorial.md), [The `iyi-web` command](docs/cli.md) |
| Routes and input | [Routing](docs/routing.md), [Parameters](docs/parameters.md), [Typed routes](docs/typed-routes.md), [Requests and responses](docs/requests-and-responses.md), [Errors](docs/errors.md), [Routers](docs/routers.md) |
| Pages | [Templates](docs/templates.md), [Static files](docs/static-files.md), [Sessions and CSRF](docs/sessions-and-csrf.md) |
| Real time | [WebSockets and server-sent events](docs/websockets-and-sse.md) |
| APIs | [OpenAPI](docs/openapi.md), [Dependencies and auth](docs/dependencies-and-auth.md), [Databases](docs/database.md) |
| Around requests | [Middleware](docs/middleware.md), [Security](docs/security.md), [Lifecycle and background tasks](docs/lifecycle-and-background.md), [Observability](docs/observability.md), [Writing a plugin](docs/plugins.md) |
| Concurrency | [Every core](docs/every-core.md), [Shared state with `Store`](docs/state.md) |
| Running it | [Configuration](docs/configuration.md), [Testing](docs/testing.md), [Deployment](docs/deployment.md) |
| Reference | [Modules](docs/modules.md), [Stability](docs/stability.md), [Benchmarks](docs/benchmarks.md), [Changelog](CHANGELOG.md) |

## Examples

[`examples/`](examples/) holds small programs, each on one topic. They import iyi-web by its path inside this repository, so run them from the repository root; arguments for the program go after `--`:

```sh
iyi run examples/json_api.iyi
iyi run examples/json_api.iyi -- -p 8080
```

<details>
<summary><b>All examples</b></summary>

| Example | Shows |
|---|---|
| [`hello.iyi`](examples/hello.iyi) | The smallest application |
| [`json_api.iyi`](examples/json_api.iyi) | A CRUD API over an in-memory store, every route typed, with its OpenAPI document |
| [`typed_json.iyi`](examples/typed_json.iyi) | `body:`, `query:` and `path:` with `Validate` rules and `response:` types, the `400`/`415`/`422` answers, and notes kept in a `HashStore` |
| [`openapi_auth.iyi`](examples/openapi_auth.iyi) | A notes API with users and roles: OAuth2's password flow issuing JWTs, user and admin providers, an API-key client, and the docs page whose "Authorize" signs in |
| [`forms_and_uploads.iyi`](examples/forms_and_uploads.iyi) | Form fields, multipart uploads with limits, and `_method` override |
| [`templates.iyi`](examples/templates.iyi) | Views in `examples/views/` with a layout, `content_for`, a partial and autoescape |
| [`routers.iyi`](examples/routers.iyi) | `Router`, `mount`, `namespace`, router filters and error pages |
| [`middleware.iyi`](examples/middleware.iyi) | A custom `Handler` with `only` and `exclude`, CORS, gzip and static files from `examples/public/` |
| [`streaming_and_sse.iyi`](examples/streaming_and_sse.iyi) | `flush`, chunked responses and server-sent events |
| [`websocket_chat.iyi`](examples/websocket_chat.iyi) | A chat room over `ws`, broadcasting to every member |
| [`cookies_and_context.iyi`](examples/cookies_and_context.iyi) | Cookies, redirects and `env.set` / `env.get`, with a value of the application's own type |
| [`sessions_and_csrf.iyi`](examples/sessions_and_csrf.iyi) | Sign-in and sign-out with an encrypted cookie session, and forms guarded by `CSRFHandler` |
| [`security.iyi`](examples/security.iyi) | Basic auth on `/admin`, security headers, request ids and a per-address rate limit |
| [`observability.iyi`](examples/observability.iyi) | A `HashStore`, Prometheus metrics, a trace span per request sent to a collector, a background task and start/stop hooks |
| [`testing.iyi`](examples/testing.iyi) | Routes in their own module, tested in-process by `testing_test.iyi` |
| [`postgres/`](examples/postgres/app.iyi) | A JSON API on PostgreSQL with a connection pool and migrations, a project of its own ([Databases](docs/database.md)) |

Each file's opening comment lists `curl` commands to try. `iyi test examples` runs the example test.

</details>

## Status

iyi-web is before 1.0. A minor release can change the API, and [Stability](docs/stability.md) says what a version number promises, how changes are announced and how to upgrade. CI builds and tests the oldest supported iyi and the latest on Linux, and the latest on Windows, on every change; an outside review of the auth, session, CSRF and request-handling code shaped 0.8 ([Security](docs/security.md)).

Bug reports and pull requests are welcome: [CONTRIBUTING.md](CONTRIBUTING.md) has how to run the tests and what CI checks, and a security problem is reported privately, as [SECURITY.md](SECURITY.md) says, not in an issue. `iyi test iyi_web` runs the suite in under a minute, and `iyi test cmd` the `iyi-web` command's.

## License

[MIT](LICENSE).

<p align="center">
  <img src="assets/logo.svg" alt="iyi-web" width="56"><br>
  <sub>Made with ❤️ for <a href="https://iyi-lang.com">iyi</a>.</sub>
</p>
