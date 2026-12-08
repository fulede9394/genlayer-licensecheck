# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
from genlayer import *
import typing
import json


@gl.evm.contract_interface
class _Wallet:
    class View:
        pass

    class Write:
        pass


def _pay(recipient: Address, amount: u256) -> None:
    # An account lives on the chain layer, so paying it is an
    # external message: it goes through this contract's ghost
    # contract and is delivered when the transaction finalizes.
    if int(amount) > 0:
        _Wallet(recipient).emit_transfer(value=amount)


# Licenses this contract can recognise, by their SPDX ids.
# A claimed license must be one of these; anything else is
# rejected at submit time, because no source could ever
# confirm an id the contract cannot read.
def _is_known_spdx(lic: str) -> bool:
    return (
        lic == "MIT"
        or lic == "Apache-2.0"
        or lic == "GPL-2.0"
        or lic == "GPL-3.0"
        or lic == "LGPL-2.1"
        or lic == "LGPL-3.0"
        or lic == "AGPL-3.0"
        or lic == "BSD-2-Clause"
        or lic == "BSD-3-Clause"
        or lic == "ISC"
        or lic == "MPL-2.0"
        or lic == "Unlicense"
        or lic == "CC0-1.0"
        or lic == "EPL-2.0"
        or lic == "BSL-1.0"
        or lic == "Artistic-2.0"
    )


def _identify_license(text: str) -> str:
    # Identify a license from the text of its LICENSE file,
    # by the distinctive headers each canonical text carries.
    # Order matters: the lesser and affero GPLs contain the
    # plain GPL's wording, so they are checked first; the
    # three-clause BSD carries an extra clause the two-clause
    # one does not, so it is checked first as well. Returns
    # the SPDX id, or "UNKNOWN" when the text matches no
    # canonical template (custom or multi-license text).
    if "GNU AFFERO GENERAL PUBLIC LICENSE" in text and "Version 3, 19 November 2007" in text:
        return "AGPL-3.0"
    if "GNU LESSER GENERAL PUBLIC LICENSE" in text and "Version 3, 29 June 2007" in text:
        return "LGPL-3.0"
    if "GNU LESSER GENERAL PUBLIC LICENSE" in text and "Version 2.1, February 1999" in text:
        return "LGPL-2.1"
    if "GNU GENERAL PUBLIC LICENSE" in text and "Version 3, 29 June 2007" in text:
        return "GPL-3.0"
    if "GNU GENERAL PUBLIC LICENSE" in text and "Version 2, June 1991" in text:
        return "GPL-2.0"
    if "Apache License" in text and "Version 2.0, January 2004" in text:
        return "Apache-2.0"
    if "Mozilla Public License Version 2.0" in text:
        return "MPL-2.0"
    if "Eclipse Public License - v 2.0" in text:
        return "EPL-2.0"
    if "Boost Software License - Version 1.0" in text:
        return "BSL-1.0"
    if "Redistribution and use in source and binary forms" in text and "Neither the name" in text:
        return "BSD-3-Clause"
    if "Redistribution and use in source and binary forms" in text:
        return "BSD-2-Clause"
    if "MIT License" in text and "Permission is hereby granted, free of charge" in text:
        return "MIT"
    if "ISC License" in text and "Permission to use, copy, modify" in text:
        return "ISC"
    if "This is free and unencumbered software released into the public domain" in text:
        return "Unlicense"
    if "CC0 1.0 Universal" in text:
        return "CC0-1.0"
    if "The Artistic License 2.0" in text:
        return "Artistic-2.0"
    return "UNKNOWN"


def _valid_repo(repo: str) -> bool:
    # A repository address looks like owner/name: exactly one
    # slash, both sides non-empty, no spaces, no parent
    # references (they would rewrite the lookup URL).
    if " " in repo:
        return False
    if ".." in repo:
        return False
    parts = repo.split("/")
    if len(parts) != 2:
        return False
    if parts[0] == "" or parts[1] == "":
        return False
    return True


class LicenseCheck(gl.Contract):
    """
    LicenseCheck - is this repository really under the license
    it claims?

    "MIT licensed" is one line in a README, and README claims
    are cheap: a repository can say MIT while its LICENSE file
    says something else entirely, or carry no license file at
    all, which means the code is not licensed to use. A license
    claim is only worth anything if the repository's own license
    record backs it.

    This contract runs that check as a service. Submitting a
    check costs a flat fee of 0.1 GEN, paid with the submission.
    The caller pins, on-chain and before anyone looks anything
    up, the repository (owner/name) and the claimed license as
    an SPDX id such as MIT or Apache-2.0. Validators then check
    the claim against two independent readings of the
    repository's own license record:

      1. the LICENSE file at the repository root, fetched raw
         from raw.githubusercontent.com and identified in code
         against the canonical license texts;
      2. GitHub's own license record for the repository, from
         the public API endpoint /repos/<owner>/<name>/license,
         whose license.spdx_id is read deterministically.

    The verdict is about the pin, not about the project:

      MATCH        - at least one readable source confirms the
                     claimed license, and no readable source
                     states a different license
      MISMATCH     - a readable source states a different
                     license than the one claimed
      NOT_FOUND    - the repository does not exist: its page,
                     its license file and its API record all
                     fail to answer
      INSUFFICIENT - the license could not be read well enough
                     to decide: the two sources disagree with
                     each other, the license text matches no
                     known template, or the repository exists
                     but carries no license at all

    Everything except the fetch itself is deterministic. The
    three fetches are agreed under strict_eq as short
    normalized strings (an SPDX id, MISSING, UNKNOWN, NONE or
    UNREADABLE); the comparison against the pin is then plain
    code, and the stored evidence is built from the same
    fields, so the evidence can never disagree with the
    verdict. No verdict is ever read out of a model's
    free-form answer. A failed fetch is never treated as
    absence: NOT_FOUND needs all three lookups to fail at
    once, and a repository that exists but has no license
    ends INSUFFICIENT, not NOT_FOUND. The GitHub API is
    rate-limited without a key, so an unreadable API answer
    is treated as "no information", never as a contradiction
    - the raw LICENSE file is the primary source, the API
    the corroborating one. Fees accrue to the contract and
    can be withdrawn by its owner.
    """

    owner: Address

    check_count: u256
    repos: TreeMap[u256, str]
    claimed_licenses: TreeMap[u256, str]
    statuses: TreeMap[u256, str]
    evidence_notes: TreeMap[u256, str]

    PENDING = "PENDING"
    MATCH = "MATCH"
    MISMATCH = "MISMATCH"
    NOT_FOUND = "NOT_FOUND"
    INSUFFICIENT = "INSUFFICIENT"

    # Flat fee per check: 0.1 GEN, in wei.
    FEE_WEI = 100000000000000000

    def __init__(self):
        self.owner = gl.message.sender_address
        self.check_count = u256(0)

    @gl.public.write.payable
    def submit_check(self, repo: str, claimed_license: str) -> int:
        repo = repo.strip()
        claimed_license = claimed_license.strip()

        assert _valid_repo(repo), "repository must look like owner/name"
        assert len(repo) <= 100, "repository too long"
        assert _is_known_spdx(claimed_license), "unknown SPDX license id"
        assert gl.message.value >= u256(self.FEE_WEI), "check fee underpaid: a check costs 0.1 GEN"

        cid = self.check_count
        self.repos[cid] = repo
        self.claimed_licenses[cid] = claimed_license
        self.statuses[cid] = self.PENDING
        self.evidence_notes[cid] = ""
        self.check_count = cid + u256(1)
        return int(cid)

    @gl.public.write
    def resolve_check(self, check_id: int) -> str:
        cid = u256(check_id)
        assert cid in self.statuses, "unknown check"
        assert self.statuses[cid] == self.PENDING, "check already resolved"

        # Copy storage into locals: non-deterministic blocks may not
        # touch contract storage, they may only capture local values.
        repo = self.repos[cid]
        claimed = self.claimed_licenses[cid]
        file_url = "https://raw.githubusercontent.com/" + repo + "/HEAD/LICENSE"
        api_url = "https://api.github.com/repos/" + repo + "/license"
        page_url = "https://github.com/" + repo

        def fetch_file() -> str:
            # Read the LICENSE file at the repository root and
            # identify it against the canonical license texts.
            # MISSING when the file is not there, UNKNOWN when
            # its text matches no known template.
            try:
                page = gl.nondet.web.render(file_url, mode="text")
            except Exception:
                return "MISSING"
            if page == "":
                return "MISSING"
            return _identify_license(page)

        file_id = gl.eq_principle.strict_eq(fetch_file)

        def fetch_api() -> str:
            # Read GitHub's own license record for the
            # repository. Returns its SPDX id, NONE when the
            # record says there is no license (or GitHub
            # could not assert one), UNREADABLE when the call
            # itself failed - the public API is rate-limited
            # without a key, so that is treated as no
            # information, never as evidence either way.
            try:
                page = gl.nondet.web.render(api_url, mode="text")
            except Exception:
                return "UNREADABLE"
            try:
                data = json.loads(page)
            except Exception:
                return "UNREADABLE"
            if not isinstance(data, dict):
                return "UNREADABLE"
            if "message" in data:
                # GitHub answers API errors (rate limit, abuse
                # detection) as JSON with a "message" field and
                # no license record. That is an unreadable
                # answer, never evidence that the repository
                # has no license: a 403 rate-limit body parsed
                # as "no license" once misjudged a real check.
                return "UNREADABLE"
            lic = data.get("license")
            if not isinstance(lic, dict):
                return "NONE"
            spdx = str(lic.get("spdx_id", ""))
            if spdx == "" or spdx == "NOASSERTION":
                return "NONE"
            return spdx

        api_id = gl.eq_principle.strict_eq(fetch_api)

        def fetch_exists() -> str:
            # The repository's own page answers 200 when the
            # repository exists and throws on 404 when it does
            # not. This is the existence signal: a license
            # lookup that fails says nothing by itself, because
            # a repository can exist without any license.
            try:
                gl.nondet.web.render(page_url, mode="text")
            except Exception:
                return "ABSENT"
            return "EXISTS"

        exists = gl.eq_principle.strict_eq(fetch_exists)

        # Deterministic decision from the three agreed values.
        file_known = file_id != "UNKNOWN" and file_id != "MISSING"
        api_known = api_id != "NONE" and api_id != "UNREADABLE"
        sources_disagree = file_known and api_known and file_id != api_id
        confirms = file_id == claimed or api_id == claimed
        contradicts = (file_known and file_id != claimed) or (api_known and api_id != claimed)

        if file_id == "MISSING":
            file_desc = "License file: missing"
        elif file_id == "UNKNOWN":
            file_desc = "License file: text matches no known license"
        else:
            file_desc = "License file: " + file_id
        if api_id == "NONE":
            api_desc = "GitHub API: no license record"
        elif api_id == "UNREADABLE":
            api_desc = "GitHub API: unreadable"
        else:
            api_desc = "GitHub API: " + api_id
        base = file_desc + ". " + api_desc + "."

        verdict = ""
        note = ""
        if file_id == "MISSING" and api_id == "UNREADABLE" and exists == "ABSENT":
            verdict = self.NOT_FOUND
            note = (
                "No repository page, license file or API record answered for '"
                + repo
                + "'; the repository does not exist."
            )
        elif sources_disagree:
            verdict = self.INSUFFICIENT
            note = (
                base
                + " The license file and the GitHub API state different licenses, so the claim cannot be decided."
            )
        elif confirms and not contradicts:
            verdict = self.MATCH
            note = (
                base
                + " Claimed license: "
                + claimed
                + ". No readable source contradicts the claim."
            )
        elif contradicts:
            verdict = self.MISMATCH
            note = (
                base
                + " Claimed license: "
                + claimed
                + ". At least one readable source states a different license."
            )
        elif file_id == "UNKNOWN":
            verdict = self.INSUFFICIENT
            note = (
                base
                + " The license file's text matches no known license template, so the claim cannot be compared."
            )
        else:
            verdict = self.INSUFFICIENT
            note = (
                base
                + " The repository exists but no readable source states a license for it, so the claim cannot be compared."
            )

        self.statuses[cid] = verdict
        self.evidence_notes[cid] = note
        return verdict

    @gl.public.write
    def withdraw_fees(self, amount_wei: int) -> int:
        # The contract owner collects the accumulated check
        # fees. Nobody else can.
        assert gl.message.sender_address == self.owner, "only the owner can withdraw fees"
        amount = u256(amount_wei)
        assert amount > u256(0), "amount must be positive"
        assert amount <= self.balance, "amount exceeds the collected fees"
        _pay(self.owner, amount)
        return int(self.balance)

    @gl.public.view
    def get_check(self, check_id: int) -> typing.Any:
        cid = u256(check_id)
        assert cid in self.statuses, "unknown check"
        return {
            "id": check_id,
            "repo": self.repos[cid],
            "claimed_license": self.claimed_licenses[cid],
            "status": self.statuses[cid],
            "evidence": self.evidence_notes[cid],
        }

    @gl.public.view
    def get_status(self, check_id: int) -> str:
        cid = u256(check_id)
        assert cid in self.statuses, "unknown check"
        return self.statuses[cid]

    @gl.public.view
    def get_fee_wei(self) -> int:
        return self.FEE_WEI

    @gl.public.view
    def get_balance(self) -> int:
        return int(self.balance)

    @gl.public.view
    def get_check_count(self) -> int:
        return int(self.check_count)
