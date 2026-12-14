# Security policy

## Reporting a vulnerability

Please do not open a public issue for a security problem. Report it
privately, either way:

- through GitHub's private vulnerability reporting:
  [open a draft security advisory](https://github.com/sdogruyol/iyi-web/security/advisories/new);
- or by email, to **dogruyolserdar@gmail.com**.

What makes a report easy to act on:

- the iyi-web version (a tag, or a commit) and the output of `iyi version`;
- a small program, or a request, that shows it;
- what you expected, what happened, and what an attacker gains.

iyi-web has one maintainer, and a person reads every report. You will get a
first answer within a week. If it is a real hole you will get a fix and a
release, and a line in the [changelog](CHANGELOG.md) naming you, unless you
would rather not be named.

## Supported versions

Only the latest release gets fixes (see [Stability](docs/stability.md)). A
security fix ships as soon as it is ready, as a patch release when the
exported surface did not move, and the changelog says that behaviour changed
and why.

## What is iyi-web's, and what is iyi's

In scope here is iyi-web's own code: the handlers (basic authentication, CSRF,
rate limiting, security headers, request ids, sessions, JWTs), routing and
the way a guard and the router read one path, static files, multipart
uploads, template escaping, WebSockets, the `iyi-web` command and the
projects it writes.

HTTP/1.1 and HTTP/2 framing, TLS, certificate checking and the cryptographic
primitives are iyi's standard library (`std/http`, `std/tls`, `std/x509` and
the modules under them), not iyi-web. Report those to
[iyi](https://github.com/iyilang/iyi/blob/master/SECURITY.md). If you cannot
tell which side a problem is on, report it here and it will be passed on.

## What has been looked at

iyi-web has not been audited. [0.8.0](CHANGELOG.md) followed an outside
review of the auth, session, CSRF and request-handling code: it found no
break in the cryptography (AES-256-GCM sessions, HS256 JWTs, masked CSRF
tokens) but defaults that failed open and some denial-of-service paths, and
fixed them. The cryptography underneath is iyi's, which says it is not
audited either.

Only two modules handle raw memory and are marked `@[Unsafe]`:
`iyi_web/server` (its socket wrapper) and `iyi_web/mask` (the WebSocket
payload mask). The compiler checks the rest, which makes those two the first
places to read for a memory-safety bug.
