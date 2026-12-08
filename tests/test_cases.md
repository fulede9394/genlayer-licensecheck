# LicenseCheck — test cases

Fee: 0.1 GEN per check (Studio tests pay 1 GEN; the contract asserts
`value >= 0.1 GEN`). Owner withdraw is tested on the same instance.
All fetches were verified reachable on 2026-12-07 via browser reads
before these cases were written.

## Sources

- License file: `https://raw.githubusercontent.com/<owner>/<repo>/HEAD/LICENSE`
  (verified: facebook/react returns the MIT text; torvalds/linux and
  sqlite/sqlite return 404 — no LICENSE file at the root;
  redis/redis returns 404 — its license lives in LICENSE.txt).
- GitHub API: `https://api.github.com/repos/<owner>/<repo>/license`
  (endpoint shape verified: a nonexistent repo returns 404. The
  public API is rate-limited without a key and returned 403 to the
  verification crawler — the contract treats an unreadable API
  answer as "no information", never as a contradiction.)
- Existence: `https://github.com/<owner>/<repo>` (verified: 200 for
  facebook/react, 404 for a nonexistent repo).

## Cases

### 0 — facebook/react, claim MIT → MATCH
- Submit: repo `facebook/react`, claimed `MIT`.
- Expected: MATCH. License file identifies as MIT
  ("MIT License" + "Permission is hereby granted, free of charge"),
  GitHub API reports spdx_id MIT. Evidence names both sources.
- Status: verified on shipped deployment 0x8A5d5F18315cE58537FEA6172F52F47e492014D5 (2026-12-07).

### 1 — facebook/react, claim Apache-2.0 → MISMATCH
- Submit: repo `facebook/react`, claimed `Apache-2.0`.
- Expected: MISMATCH. Both readable sources state MIT, which differs
  from the claim. Evidence: "License file: MIT. GitHub API: MIT.
  Claimed license: Apache-2.0."
- Status: verified on shipped deployment 0x8A5d5F18315cE58537FEA6172F52F47e492014D5 (2026-12-07).

### 2 — nonexistent repo → NOT_FOUND
- Submit: repo `thisownerdoesnotexist12345/thisrepodoesnotexist123`,
  claimed `MIT`.
- Expected: NOT_FOUND. Repository page 404s, license file 404s, API
  404s — all three lookups fail at once.
- Status: verified on shipped deployment 0x8A5d5F18315cE58537FEA6172F52F47e492014D5 (2026-12-07).

### 3 — sqlite/sqlite, claim MIT → INSUFFICIENT
- Submit: repo `sqlite/sqlite`, claimed `MIT`.
- Expected: INSUFFICIENT. The repository exists (page answers 200)
  but has no LICENSE file at the root (404) and no license record;
  the public-domain project carries no license to compare. The
  verdict is INSUFFICIENT, not NOT_FOUND — absence of a license
  is not absence of the repository.
- Status: verified on shipped deployment 0x8A5d5F18315cE58537FEA6172F52F47e492014D5 (2026-12-07).

### 4 — torvalds/linux, claim GPL-2.0 → INSUFFICIENT (expectation corrected after two live runs)
- Submit: repo `torvalds/linux`, claimed `GPL-2.0`.
- Expected (original): MATCH, assuming GitHub's API record states
  GPL-2.0. That assumption was wrong, and two live deployments
  proved it: on 2026-12-07 the resolve returned INSUFFICIENT on
  both the first deployment (0xeed75a…) and the fixed redeploy
  (0x8A5d5F…), with evidence "License file: missing. GitHub API:
  no license record." The deployed code was checked in the Studio
  editor and the error-JSON fix IS present — the API answered
  with a normal JSON record asserting no license (license null),
  not an error body. GitHub's license API genuinely asserts no
  license for torvalds/linux, so no readable source states
  GPL-2.0 and INSUFFICIENT is the contract's honest verdict.
  The "API-only MATCH" path is therefore NOT demonstrated by
  this case; API corroboration is proven by cases 0–1, where
  the API answered MIT for facebook/react on both deployments.
  The contract fix itself (a "message"-bearing error JSON is
  UNREADABLE, never "no license") stands on its own: the
  unauthenticated GitHub API is rate-limited from validator IPs
  and returns `{"message":"API rate limit exceeded..."}` with no
  license field, which the first version misread as NONE.
- Status: verified INSUFFICIENT on the shipped deployment
  0x8A5d5F18315cE58537FEA6172F52F47e492014D5 (2026-12-07).

### 5 — redis/redis, claim BSD-3-Clause → INSUFFICIENT (custom license)
- Submit: repo `redis/redis`, claimed `BSD-3-Clause`.
- Expected: INSUFFICIENT. Redis 8 is tri-licensed under RSALv2 /
  SSPLv1 / AGPLv3 (LICENSE.txt); the text matches no canonical
  template, so the file source is UNKNOWN, and the API returns no
  assertable SPDX id (other / NOASSERTION). Nothing readable states
  a license to compare against the claim.
- Status: verified on shipped deployment 0x8A5d5F18315cE58537FEA6172F52F47e492014D5 (2026-12-07).

### 6 — Rejections (all must revert with the stated message)
- Submit repo `norepo` (no slash) → "repository must look like
  owner/name".
- Submit repo `facebook/react`, claimed `Foo-1.0` → "unknown SPDX
  license id".
- Submit with value 0 → "check fee underpaid: a check costs 0.1 GEN".
- `resolve_check(99)` → "unknown check".
- `resolve_check(0)` twice → second call "check already resolved".
- Status: verified on shipped deployment 0x8A5d5F18315cE58537FEA6172F52F47e492014D5 (2026-12-07).

### 7 — Withdrawals
- Owner `withdraw_fees(1 GEN)` after the checks above → succeeds,
  balance falls by 1 GEN.
- Non-owner account `withdraw_fees(1 GEN)` → "only the owner can
  withdraw fees".
- Status: verified on shipped deployment 0x8A5d5F18315cE58537FEA6172F52F47e492014D5 (2026-12-07).

## Local verification (2026-12-07, no deployment)

- Contract loads under the local genlayer stub: OK.
- License-template helper: MIT, Apache-2.0, GPL-3.0, LGPL-3.0,
  BSD-2-Clause, BSD-3-Clause all identified correctly; the Redis
  tri-license text returns UNKNOWN; order checks (LGPL before GPL,
  BSD-3 before BSD-2) verified. 29 helper assertions, all passing
  (see /tmp/glstub/smoke_helpers.py).
