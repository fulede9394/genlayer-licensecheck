# LicenseCheck — portal submission materials

## One-liner (≤180 chars)

Open-source license verification: pin a repo and its claimed SPDX license, and GenLayer validators check the claim against the repo's LICENSE file and GitHub's own license record.

## Overview (≤1000 chars)

LicenseCheck verifies open-source license claims. A README can say MIT while the LICENSE file says something else, or a repo can carry no license at all. The caller pins the repository (owner/name) and the claimed license as an SPDX id on-chain, and pays a flat 0.1 GEN fee. Validators check the claim against two independent readings of the repository's own license record: the LICENSE file at the repository root, fetched raw and identified in code, and GitHub's own license record from its public API. The verdict is MATCH when a readable source confirms the claim and none contradicts it, MISMATCH when a readable source states a different license, NOT_FOUND only when the repo page, the license file and the API record all fail, and INSUFFICIENT when the sources disagree, the license text matches no known template, or the repository exists but carries no license. Evidence is built from the same fields the verdict rests on, so it can never disagree with the verdict.

## Expected verification outcome (≤500 chars)

Check 0 (facebook/react, MIT) resolves MATCH; check 1 (same repo, Apache-2.0) resolves MISMATCH; check 2 (nonexistent repo) resolves NOT_FOUND; check 3 (sqlite/sqlite, no license) resolves INSUFFICIENT; check 4 (torvalds/linux, GPL-2.0) resolves INSUFFICIENT (GitHub's API asserts no license record for it); check 5 (redis/redis, custom tri-license) resolves INSUFFICIENT. Bad repos, unknown SPDX ids and unpaid submissions are rejected; only the owner can withdraw fees.

## How-to steps

1. Open the live demo (Website link below). The checks load from the contract with no wallet connected.
2. Read check 0 (facebook/react, MIT): MATCH — the LICENSE file and GitHub's API record both say MIT.
3. Read check 1 (same repo, Apache-2.0): MISMATCH. Read check 2 (nonexistent repo): NOT_FOUND. Read check 3 (sqlite/sqlite): INSUFFICIENT — the repo exists but has no license.
4. Read check 4 (torvalds/linux, GPL-2.0): INSUFFICIENT — the kernel has no LICENSE file at its root and GitHub's API asserts no license record for it, so no readable source states GPL-2.0. Read check 5 (redis/redis): INSUFFICIENT — a custom tri-license matches no template.
5. Or run your own cycle: connect a wallet, submit a check for any public repo and claimed SPDX license (0.1 GEN), then resolve it.

## Links

- Contract (StudioNet explorer): https://explorer-studio.genlayer.com/address/0x8A5d5F18315cE58537FEA6172F52F47e492014D5
- Demo: https://genlayer-licensecheck.vercel.app/
- GitHub: https://github.com/fulede9394/genlayer-licensecheck
