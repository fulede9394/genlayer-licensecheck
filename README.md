# LicenseCheck

Open-source license verification on GenLayer: pin a repository and its
claimed license, and validators check the claim against the
repository's own license record.

## The problem

A README can say MIT while the LICENSE file says something else, or a
repository can carry no license file at all — in which case the code
is not licensed to use. A license claim is only worth anything if the
repository's own license record backs it.

## Design

`submit_check(repo, claimed_license)` costs a flat **0.1 GEN** fee.
The caller pins, on-chain and before any lookup:

- `repo` — `owner/name`, e.g. `facebook/react`
- `claimed_license` — an SPDX id such as `MIT` or `Apache-2.0`
  (must be one of the 16 ids the contract can recognise)

`resolve_check(check_id)` checks the claim against two independent
readings of the repository's own license record:

1. **The LICENSE file** at the repository root, fetched raw from
   `raw.githubusercontent.com` and identified in code against the
   canonical license texts (MIT, Apache-2.0, GPL-2.0/3.0,
   LGPL-2.1/3.0, AGPL-3.0, BSD-2/3-Clause, ISC, MPL-2.0, Unlicense,
   CC0-1.0, EPL-2.0, BSL-1.0, Artistic-2.0). Order matters: the
   lesser/affero GPLs are checked before the plain GPL, BSD-3 before
   BSD-2.
2. **GitHub's own license record**, from the public API endpoint
   `/repos/<owner>/<name>/license`, whose `license.spdx_id` is read
   deterministically.

Verdicts:

| Verdict | Meaning |
|---|---|
| `MATCH` | A readable source confirms the claim, and no readable source states a different license |
| `MISMATCH` | A readable source states a different license than the one claimed |
| `NOT_FOUND` | The repository does not exist — its page, its license file and its API record all fail |
| `INSUFFICIENT` | The sources disagree, the license text matches no known template, or the repository exists but carries no license |

Everything except the fetch is deterministic: the three fetches are
agreed under `strict_eq` as short normalized strings, the comparison
is plain code, and the stored evidence is built from the same fields
the verdict rests on. No verdict is ever read out of a model's
free-form answer. A failed fetch is never treated as absence, and the
rate-limited GitHub API is treated as "no information" when it does
not answer — never as a contradiction. The raw LICENSE file is the
primary source; the API corroborates.

## Deployed

- Network: GenLayer StudioNet (chain 61999)
- Contract: `0x8A5d5F18315cE58537FEA6172F52F47e492014D5`
- Deploy tx: `0xf733ea38fbf20a0864b2e57fc98aedf70329d7c878420d7e6810e57343ec0796` (FINALIZED, 2026-12-07; fixed redeploy — first deploy 0xeed75aeA87336EC7Ba9edbcBFb0EAe1BD5A4C72C superseded)
- Explorer: https://explorer-studio.genlayer.com/address/0x8A5d5F18315cE58537FEA6172F52F47e492014D5
- Demo: https://genlayer-licensecheck.vercel.app/
- Repository: https://github.com/fulede9394/genlayer-licensecheck

## Fee

0.1 GEN per check (`FEE_WEI = 100000000000000000`). Fees accrue to the
contract; only the owner can withdraw them (`withdraw_fees`).

## Tests

Full case list in `tests/test_cases.md` (8 cases). Headline cases,
all verified fetchable before writing:

- `facebook/react` + `MIT` → MATCH (file and API both say MIT)
- `facebook/react` + `Apache-2.0` → MISMATCH
- nonexistent repo → NOT_FOUND
- `sqlite/sqlite` + `MIT` → INSUFFICIENT (repo exists, no license)
- `torvalds/linux` + `GPL-2.0` → INSUFFICIENT (no LICENSE file at root and GitHub's API asserts no license record; verified on two deployments)
- `redis/redis` + `BSD-3-Clause` → INSUFFICIENT (custom tri-license)
- Rejections: bad repo shape, unknown SPDX id, unpaid submit,
  unknown/double resolve; owner withdraw succeeds, non-owner fails.

Local verification 2026-12-07: both contracts load under the local
genlayer stub; 29 helper assertions (license templates, repo/date/code
validation, FX parsers) all pass.
