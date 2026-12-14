# iyi-web compared with Kemal

Versions compared in sections 1-4, the state at the start: iyi-web `main`
(on iyi 0.14.0) and Kemal 1.14.0. Kemal sources: `src/kemal/*.cr`. Facts
about iyi were read from the installed toolchain (`iyi` 0.14.0,
`~/.local/share/iyi`). Section 5 is brought up to iyi-web 0.9.1 on iyi
0.22.0.

## Summary

The routing, DSL and middleware core is largely the same. The gaps fall into
two groups:

1. Six cases where iyi-web behaved differently from Kemal, and wrongly. Each
   was reproduced.
2. Missing features. Some of them first need changes in iyi itself.

Sections 1–4 describe the state at the start; section 5 records what has been
done and what remains.

## 1. Verified defects

| Case | iyi-web | Kemal |
|---|---|---|
| Panic in a handler | The connection closes without a response, and **every other connection** open at that moment closes too | Answers 500 and leaves other requests alone (`exception_handler.cr`) |
| Client disconnects while the response is being written | `panic: cannot write to socket`; other connections close too | Only that request is affected |
| CR/LF in a header (`%0d%0a` through `env.redirect(query)`) | A forged `Set-Cookie: injected=1` header is added to the response: header injection | `HTTP::Headers` rejects the invalid character |
| `/users/:id` together with `/users/:user_id/posts` | The second route gets the parameter as `id`; `user_id` is empty | `Radix::Tree::SharedKeyError` at registration |
| The same route twice | The second silently replaces the first | `Radix::Tree::DuplicateError` at registration |
| A request for `/about/` | 404 | Matches `/about` (the radix tree tolerates a trailing `/`) |

**Causes:**
- **Panic and disconnecting client:** Every connection runs in the same
  `group`, and iyi's group rule cancels all sibling tasks on the first failure
  (`concurrency.iyi`, `child_finished`). The panicked task stays in the group's
  list and is raised again as `a task panicked` when the server stops.
- **A second panic during cancellation:** The iyi runtime also reported
  `panic: two fibers waiting on one fd`.
- **Header injection:** iyi-web's `Headers` type wrote values without checking
  them.
- **Parameter name:** The parameter name was stored on the tree node rather
  than on the route, so the first name defined won.
- **Trailing `/`:** When the path was split into segments, the empty piece
  after the trailing slash counted as a segment.

## 2. Missing features

Size: S small, M medium, L large.

| Area | Kemal has | Size | Needed on the iyi side first |
|---|---|---|---|
| Error pages | `error 500`; a detailed error page in development and a plain one in production (`show_exceptions`); `error 404 do \|env, ex\|`; `error HTTP::Status`; `error MyException`; 413 for an oversized body | M | The panic message can be read through `Panicked#text`; `error` per exception class has no direct equivalent in iyi |
| JSON parameters | `env.params.json`: `application/json` and `application/*+json`; an array under the `_json` key; 400 for malformed JSON | S | None; `JSON.parse?` is available |
| File uploads | `params.files`, `all_files` (`name[]`), `FileUpload` (path, filename, headers, size); writing to a temporary file and deleting it when the request ends; `max_file_uploads` (128), `max_multipart_form_field_size` (8 MiB), 413 | M | std has no multipart parser; `File.tempfile` exists |
| Parameter details | Several values for one key (`fetch_all`), `raw_body`, parsing on demand | S | `std/uri` Params panics on a malformed `%`, so it cannot be used directly |
| Incremental responses | `response.flush`, `headers_sent?`, `discard_unsent_body` | M | None. iyi-web writes the whole response as one String |
| SSE | `sse "/x" do \|stream, env\|`; `send(data, event:, id:, retry:)`, `comment`, `flush`, `close`; a HEAD short-circuit; CR/LF rejected in `event`/`id` | S (once responses stream) | Incremental responses |
| WebSocket | `ws` DSL and `Router#ws`; handshake (101/400/426); GET only (405); Origin check (`websocket_allowed_origins`, 403); `on_message`, `on_binary`, `on_ping`, `on_pong`, `on_close`, `send`, `ping`, `close` | L | **Two fibers cannot wait on the same socket at once** (`two fibers waiting on one fd`): a fiber writing to a socket (a broadcast) while another waits to read from it panics. The runtime needs separate read and write waits. SHA-1 and base64 are available |
| Static files | gzip (`Accept-Encoding` negotiation, `Vary`), precompressed `.gz`, 304 via ETag/Last-Modified, Range (206/416/multipart), `dir_listing`, `dir_index`, a trailing-`/` redirect for directories, a `static_headers` hook, `nosniff` and `Accept-Ranges`, the system MIME table | M | gzip compresses in one pass and cannot stream; files have no `seek` |
| `send_file` | Range, gzip, `disposition:`, RFC 6266/8187 filename encoding, `Slice` data, HEAD without reading the file | S–M | iyi-web writes the filename unescaped: a header injection risk |
| Templates | `render "v"`, `render "v", "layout"` and `content`, `content_for`/`yield_content` | S–M | Nested `Eiy.render` calls collide on the fixed name `__buf__` |
| Context | Typed storage with `env.set/get/get?` (Nil, String, Int32, Int64, Float64, Bool), `add_context_storage_type`, `env.route`, `route_found?` | S | None |
| Helpers | `redirect(url, status, body:, close:)`, `status(HTTP::Status)`, `json(data)` for any type, a `content_type:` parameter, `halt env, status_code:, response:`, `headers(env, hash)`, `gzip true` | S | None |
| Middleware | `only`/`exclude` with `only_match?`/`exclude_match?`, `use(handler, position)`, `use(path, [handlers])` | S | None |
| Filters | `before_all` also runs on 404/405; `:id` and `*` patterns in paths; several paths for one filter; error pages after before filters | S | None |
| Cookies | `HTTP::Cookie`: `Domain`, `Expires`, deletion with a past date | S | None |
| Logging | `200 GET / 1.2ms` through Crystal's `Log`; a swappable logger | S | `std/log` is available |
| Shutdown | Trapping SIGINT/SIGTERM, a shutdown message, finishing in-flight requests for up to `shutdown_timeout` (30 s) | M | **std has no signal trapping**. iyi-web has a `shutdown_message` setting that nothing uses; the `in_flight` counter is not decremented after a panic |
| Command line | `-b`, `-p`, `-s`, `--ssl-key-file`, `--ssl-cert-file`, `-h`, `extra_options` | S | `std/option_parser` exists but panics on errors |
| TLS | `config.ssl`, `bind_tls` | L | iyi's own library has no TLS, and it cannot be combined with `--crystal` mode. It needs an OpenSSL binding or a reverse proxy |
| Listening options | `reuse_port` and unix sockets through `Kemal.run do \|config\|` | M | std/socket has no SO_REUSEPORT, unix sockets or IPv6 |

Not in Kemal's core, but seen in its examples:
- **JSON models:** Reading user types from JSON (like `JSON::Serializable`) is
  not in `std/json`; it could be written with iyi's `derive`.
- **Examples:** Kemal ships with 16 examples; iyi-web has only `hello`.
- **Sessions and basic auth:** Separate libraries in Kemal too (kemal-session,
  kemal-basic-auth).
- **Route cache:** Kemal's LRU route cache is a performance feature; iyi-web
  does not need one because its route lookup is already cheap.

## 3. In iyi-web but not in Kemal

- `head` route definitions.
- A built-in `CORSHandler`.
- `env.params["x"]`, which searches every source in turn.
- The `PORT` environment variable and keep-alive settings (`keepalive`,
  `max_keepalive_requests`).
- Route return types checked at compile time (`IntoBody`). Kemal silently
  turns any return value other than a String into `""`.
- `iyi_web/harness` for testing requests without a socket.

## 4. Roadmap

1. **Security and robustness:** blocking CR/LF in headers; running each
   connection separately and answering a panic with 500; an error for a
   repeated route; different parameter names at the same position; trailing
   `/` support.
2. **Easy parity:** `params.json`, 413, helper method signatures, typed
   storage, `only`/`exclude`, the position and list forms of `use`, gzip
   middleware, filter behaviour, cookie attributes, ETag and 304 for static
   files, `render` with layouts.
3. **Structural:** incremental responses; SSE; file uploads; Range.
4. **Needed in iyi first:**
   - separate read and write waits per socket (WebSocket depends on this)
   - socket errors returned as values instead of panics
   - signal trapping
   - TLS
   - SO_REUSEPORT, unix sockets, IPv6

   Then: WebSocket, graceful shutdown, the `-s` flag.

## 5. Status

iyi-web 0.9.1, on iyi 0.22.0, the oldest it supports. `iyi test iyi_web`
passes in all 54 test files, `iyi test cmd` in its three and `iyi test
examples` in its one. Every example was built, run and exercised with curl
when it was written; WebSockets with Node's client, and over TLS with
Python's.

iyi 0.14.1 lifted most of what section 4 listed as needed in iyi first:
`std/signal`, read and write timeouts, `SocketError` values instead of
panics, one reader and one writer per descriptor, IPv6, unix sockets and
`IO#seek`.

iyi 0.18.0 lifted TLS: std/tls has a server (`TlsServer`,
`TlsServerConfig`), which iyi-web serves HTTPS and `wss://` over. Its
streaming compressor (`Deflater`) and media-type table (`std/mime`) closed
the last static-file gaps. Since then iyi-web's transport is std/http's own
connection handler (`Server.handle`), which brought HTTP/2, TLS 1.2, mutual
TLS, Let's Encrypt certificates, streamed request bodies and zstd
([Transport](docs/transport.md)).

### Fixed defects

All six cases from section 1:

- **Panic in a handler:** Each connection runs in its own `group`. A request
  that panics gets the `error 500` page, or the built-in page when there is
  none; the panic message is shown only in development (`show_exceptions`).
  Only that connection closes; the others are not affected.
- **Disconnecting client:** Only that request ends. The runtime still writes
  a line to stderr for the caught panic (see Remaining).
- **Header injection:** A control character in a header name or value is
  refused with a panic. `send_file` encodes the filename per RFC 6266/8187.
- **Parameter names:** Each route reads its own names. `/users/:id` and
  `/users/:user_id/posts` work together; Kemal raises an error here.
- **The same route twice:** The program stops with an error at startup.
- **Trailing `/`:** A request for `/about/` goes to the `/about` route.

Found later and fixed:

- **Connections accepted together:** the accept loop's block captured one
  variable that every accept overwrote, so connections accepted at the same
  moment were served by one task; 40 parallel clients got 20 answers.
- **Request bodies:** the buffer grew by concatenation and was parsed again
  after every read, so a body cost the square of its size (64 MB: 19.3 s,
  now 0.24 s). `Expect: 100-continue` is answered.
- **Error pages written with a helper** (`env.json` in an `error` block) were
  sent empty.
- **Static files on Windows:** `%5C` decodes to `\`, a separator to
  Windows, so `/..%5C..%5Cfile` walked out of the public folder; `\` and
  `:` are now refused there.
- **Head size:** a head could be a megabyte, and its header table was
  built in quadratic time: 90,000 short fields stalled every client for
  4.7 s. The request line is held to 8 KiB (414) and the fields to 16 KiB
  (431), Crystal's bounds, and the table is built in linear time.
- **Leading empty lines:** a request led by `\r\n` was buffered whole,
  past the body limit, and parsed again after every read; they are
  skipped as `std/http` skips them.
- **`If-Modified-Since`:** an impossible date (`31 Feb`) was a 500; it is
  ignored.
- **WebSocket:** empty continuation frames grew memory without bound, and
  a send waiting for the write lock could write a data frame after the
  close frame.

### Closed gaps

| Area | Done |
|---|---|
| Error pages | `error 500`, `show_exceptions`, 413. An error status set by a before filter also gets its error page; a page may be written with `env.json` and the other helpers. `error 404 do \|env, err\|` with the cause (`Panicked`, a returned error, or a `StatusError`). Kemal's `error MyException` is `error MyError do \|env, err\|` for an `Error` type a route returns; a panic reaches `error Panicked` / `error Error` |
| JSON parameters | `env.params.json`, `_json`, 400 for malformed JSON |
| File uploads | `params.files`, `all_files`, `FileUpload`, both limits and 413. Each file is written into a directory of its own, with an unguessable name and mode 0700, and deleted after the response |
| Parameter details | `raw_body`, `query_all` / `body_all` (Kemal's `fetch_all`). JSON and multipart bodies are parsed on first use |
| Incremental responses | `flush`, `headers_sent?`, a chunked body on HTTP/1.1. A panic discards the unsent body |
| SSE | `sse`, `Router#sse`, `EventStream` (`send`, `comment`, `close`); a HEAD short-circuit; line breaks rejected in `event`/`id` |
| WebSocket | `ws`, `Router#ws`; handshake with 101, 400, 403 (`websocket_allowed_origins`), 405 and 426; `on_message`, `on_binary`, `on_ping`, `on_pong`, `on_close`, `send`, `send_binary`, `ping`, `pong`, `close`; sends from any fiber |
| Static files | gzip and deflate (`Vary`) at any size, compressed as the file is read; precompressed `.gz` files; 304 via ETag/Last-Modified, Range (206, 416, `multipart/byteranges`), `dir_index`, `dir_listing`, a trailing-`/` redirect for directories, `static_headers`, `nosniff`, `Accept-Ranges`; files streamed from disk, HEAD without reading them; types from `std/mime` |
| `send_file` | Range, gzip under Kemal's conditions, `disposition:`, filename encoding, streamed from disk, HEAD without reading the file; `send_data` for bytes in memory |
| Templates | `render` (with a layout), `content_for`, `yield_content`; nested `render` works; `<%= %>` escapes what it prints unless it is marked `raw(...)` (Kemal's ECR does not escape) |
| Context | `set`/`get`/`get?`, `route_pattern`, `route_found?`. A value of any type is stored and read back by type, `env.get("user", User)`, in place of `add_context_storage_type` and `.as(User)` |
| Helpers | Everything in the row; `status` takes the code as an `Int32` rather than an `HTTP::Status` |
| Middleware | `only`/`exclude`, `use(handler, position)`, `use(path, [handlers])`, `CompressHandler` |
| Filters | Everything in the row |
| Cookies | `domain`, `expires`, `delete_cookie`; values are encoded and decoded |
| Logging | `Logger` / `StdoutLogger`, `logger`, `log "message"`, `logging false` |
| Shutdown | INT and TERM drain: the listener closes, idle connections close, requests in flight finish within `shutdown_timeout` (30 s); a second signal cuts off at once; `shutdown_message` |
| Command line | `-b` (IPv4 or IPv6), `-p`, `-s`, `--ssl-key-file`, `--ssl-cert-file`, `-h`, `extra_options`; also `--ssl-min-version 1.2` and `--ssl-client-ca FILE` (not in Kemal) |
| TLS | `config.ssl` (a `TlsServerConfig`), `bind_tls`, `wss://`; TLS 1.3 and 1.2 over iyi's own std/tls, with mutual TLS (`client_roots`, `env.request.peer_certificates`) |
| Listening options | IPv6 and `unix_socket` (with TLS too); `read_timeout`, `write_timeout` and `idle_timeout` (not in Kemal) |
| Installation | `iyi get github.com/sdogruyol/iyi-web` writes `require github.com/sdogruyol/iyi-web v0.9.1` to `iyi.mod`, and files write `import github.com/sdogruyol/iyi-web/iyi_web/dsl::*`; with `--as web` the line ends `as web` and files write `import web/iyi_web/dsl::*` (iyi 0.18.0 and later); `iyi-web new` writes a project that already requires it |
| Examples | Fifteen programs and a PostgreSQL project, from `hello` to a JSON API, typed routes with OpenAPI and JWT sign-in, uploads, templates, routers, middleware, SSE, a WebSocket chat room, cookies, metrics and tracing, and in-process testing |

### Beyond Kemal

Since the gaps above closed, iyi-web has grown past what Kemal offers, in
the direction of FastAPI:

- Every request is served on whichever core is free, and a route that would
  race on shared state does not compile ([Every core](docs/every-core.md));
  `Store` keeps shared state behind one lock ([state](docs/state.md)).
- Typed routes read the path, query string, headers and JSON body into the
  application's own types and validate them before the block runs
  ([Typed routes](docs/typed-routes.md)), and the same declarations make an
  OpenAPI 3.1 document with a Swagger UI page ([OpenAPI](docs/openapi.md)).
- Dependencies, bearer tokens, HS256 JWTs, API keys and OAuth2's password
  flow ([Dependencies and auth](docs/dependencies-and-auth.md)).
- `on_start`/`on_stop` hooks, background tasks, Prometheus metrics and W3C
  trace context tracing ([Lifecycle](docs/lifecycle-and-background.md),
  [Observability](docs/observability.md)).
- The `iyi-web` command: `new` scaffolds a project, `dev` rebuilds it on
  every save ([cli](docs/cli.md)).
- HTTP/2 beside HTTP/1.1 (h2c, and h2 by ALPN over TLS), certificates from
  Let's Encrypt (`config.autocert`), request bodies read as they arrive
  (`stream_bodies`), multipart uploads streamed to disk, and zstd or gzip
  answers (`config.compress`) ([Transport](docs/transport.md)). Kemal
  serves HTTP/1.1 and leaves certificates to the operator.

### Remaining

Possible within iyi-web:

- `error HTTP::Status`: `std/http` has no status enum; `error` takes the
  code as an `Int32`.
- Headers set after a streamed file response has started (an after filter,
  `CompressHandler`) are not sent; Kemal behaves the same.
- WebSocket subprotocols and `permessage-deflate` (Kemal has neither).
  WebSocket sessions are not closed with `1001` when the server drains; they
  are cut off at `shutdown_timeout`.
- A command-line flag for `unix_socket`.

Differences that come from iyi's TLS: std/tls's server speaks TLS 1.3 and
1.2 (1.2 only with the extended master secret, so LibreSSL's 1.2 clients
are refused), with Ed25519, P-256 or RSA certificates and PKCS #8 keys,
where Kemal takes whatever OpenSSL does; and std/tls has not been audited
yet.

Needing changes in iyi first:

| Missing in iyi | iyi-web feature waiting on it |
|---|---|
| SO_REUSEPORT in std/socket (not in 0.22.0) | `reuse_port` |
| A body limit in std/http above its fixed 64 MiB (`Server::MAX_BODY`) | `max_request_body_size` above 64 MiB; std/http refuses a larger body whatever the setting says |
| A caught panic that the runtime does not print (0.18.0 still prints it) | No `iyi: panic:` line on stderr when a client disconnects mid-response, or a write times out |

Problems found in iyi and worked around in iyi-web. The first four were fixed
in iyi 0.14.1 or 0.15.0, and the three marked so by 0.18.0, which the oldest
iyi iyi-web supports (0.22.0) includes:

- `File.tempfile` derived a predictable name and wrote through a symlink
  planted there (fixed in 0.14.1). iyi-web still spools each upload into a
  randomly named directory with mode 0700.
- `std/uri` `Params.parse` panicked on a malformed `%` (fixed in 0.14.1: it
  is lenient now). iyi-web keeps its own decoder (`codec.iyi`).
- In a program that imports `std/file`, an unseeded `Random.new` did not
  compile (fixed). `token.iyi` now falls back to it where there is no
  `/dev/urandom`.
- A block referring to a top-level constant defined further down the file
  failed with `BUG: __iyi_once is not defined` (fixed).
- `std/option_parser` panics on invalid input unless `invalid_option` and
  `missing_option` handlers are set. iyi-web uses its own `CLIParser`.
- `File.exists?` answered false for a unix socket's file, because it opened
  the path for reading; `File.info?` reports it (fixed in 0.17.0, which
  opens with `O_PATH` on Linux - so `exists?` no longer says whether a
  file can be read, and `token.iyi` asks `File.readable?` of
  `/dev/urandom`).
- A method a subclass inherits could not call a top-level function of its
  module by its short name ("not brought into scope"); the full name works
  (fixed by 0.18.0).
- An integer literal passed to an imported function taking `Int64` was not
  autocast, and the error said the function is not in scope (fixed by
  0.18.0).
- `JSON.to_json` refuses a hash whose values are a union, such as
  `{"version" => 1, "healthy" => true}` (still so in 0.18.0).
- A closure captures a variable rather than its value, and a `while` body is
  not a scope, so a task spawned in a loop sees the loop's last value. This
  is Crystal's rule too; it caused the accept-loop bug above.
