# Stability

What a version number of iyi-web promises, what it leaves out, and how to
upgrade without surprises. iyi-web is before 1.0: this page says what that
costs you.

## Version numbers

Releases are tagged `vX.Y.Z`, and the number is chosen from what the
exported surface did since the last tag. `iyi mod release` compares the two
and says what the next release has to be; the `surface` job of CI runs it on
every pull request, so a change that moves the surface shows in its log.

| What changed in the exported surface | Before 1.0 | From 1.0 |
|---|---|---|
| Something is gone, a signature or a default changed, or a trait gained a required method | minor (`0.9.0` to `0.10.0`) | major |
| Something is new (a def that only gained defaulted parameters included) | patch | minor |
| Nothing moved | patch | patch |

A program that compiles against `0.9.0` therefore compiles against every
`0.9.z`. Moving to the next minor can break it, and the
[changelog](https://github.com/sdogruyol/iyi-web/blob/master/CHANGELOG.md)
says where.

## What the surface is

Every `pub` name of the modules in [Modules](modules.md): the types, their
`pub` methods and parameters (names, types and defaults), the settings in
[Configuration](configuration.md), the DSL in `web/iyi_web/dsl`, and the
test helpers in `web/iyi_web/harness`.

Not covered, and free to change in any release:

- what is not `pub`, and any module that [Modules](modules.md) does not
  list (`iyi_web/templates/process`, for one);
- the wording of error messages, panics and log lines;
- the markup of the pages iyi-web writes itself, its error pages and the
  Swagger UI page, and the files `iyi-web new` writes (they are yours once
  written);
- performance. The [benchmarks](benchmarks.md) say what was measured, once.

## Behaviour changes

The compiler sees a signature and cannot see what a method does with its
arguments. A change a program can observe without a recompile, a default
that now answers differently, a header that is now refused, a cookie read
another way, is made in a minor release before 1.0 and is listed under
`Upgrading from X.Y` in the changelog, with what to write instead.
0.8.0 did this for cookies and for `only` / `exclude`, and 0.9.0 did it
again for `only` / `exclude`.

The exception is a security fix. It ships as soon as it is ready, in a patch
when the surface did not move, and the changelog says that behaviour
changed and why.

## Removing things

Before 1.0 a name can go in any minor release without a deprecation period;
past releases have done so (`Removed` in the changelog). Each removal is
listed under `Upgrading from X.Y` with what replaces it.

From 1.0 a name is deprecated in a minor release, under `Deprecated` in the
changelog, and removed no sooner than the next major.

## iyi versions

The [requirements](installation.md#requirements) name the oldest iyi an
iyi-web release builds with, and CI builds and tests that one and the latest
iyi on every change (Windows on the latest only).

- Raising the oldest iyi is a minor release before 1.0, a major from 1.0,
  and is the first item under `Upgrading from X.Y`. 0.8.0 raised it to
  0.22.0.
- iyi is before 1.0 too, and a new iyi can refuse code an older one took
  (its `Share` and `Unsafe` rules have tightened between releases). When a
  new iyi breaks iyi-web, the fix is made on `master` and released as the
  surface allows. No release lags iyi by a promised time.

## Which releases get fixes

The latest release. Fixes land on `master` and ship in the next release;
there are no maintenance branches for older minors. Staying on an older
minor means taking a fix by moving up.

## Upgrading

1. Pin a release: `iyi get github.com/sdogruyol/iyi-web@v0.10.0`, which keeps
   the short name your `iyi.mod` already has. `iyi get -u` moves to the
   latest.
2. `iyi get -u --check` says whether a newer release exists without
   changing anything.
3. Read the changelog from your version to the new one, the `Upgrading from`
   sections first. Anything that changed behaviour without changing a
   signature is there and nowhere else.
4. Build, run your tests, then your program. The compiler finds every
   signature change; only the changelog and your tests find the rest.
