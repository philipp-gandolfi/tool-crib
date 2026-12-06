# tool-crib

[![tests](https://github.com/philipp-gandolfi/tool-crib/actions/workflows/tests.yml/badge.svg)](https://github.com/philipp-gandolfi/tool-crib/actions/workflows/tests.yml)

**A shop can own the right tool and still buy it again because nobody can find it. tool-crib replays a crib's event log against a simple routine and names every break: a purchase before the record was reconciled, a tool returned without inspection, a tool on the shelf that the record does not know.**

Status: `alpha` · Apache 2.0 · Python 3.11–3.13 · standard library at runtime

## Try it in two minutes

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/philipp-gandolfi/tool-crib?quickstart=1)

**No install:** open a codespace, wait until the terminal is ready (about two minutes), then run `tool-crib demo`. A codespace runs on the free monthly hours of your own GitHub account.

With pip:

```sh
git clone https://github.com/philipp-gandolfi/tool-crib
cd tool-crib
python3 -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e .
tool-crib demo
```

## What you will see

```text
MODEL data: an invented month in a small machine shop's tool crib.
  TC-07 line  7: purchase of bore gauge 20 mm before the record was reconciled.
  TC-08 line  7: purchase of bore gauge 20 mm without approval.
  TC-09 line  7: Duplicate purchase: bore gauge 20 mm bought while BG-20-01 was usable in the record.
  TC-06 line  8: BG-20-01 recorded at C3, found at D4.
  TC-04 line  9: EM-12-01 returned without an inspection result.
  TC-05 line 15: SP-08-01 found on the shelf but not in the record.
Duplicate purchases: 1 of 2 purchases
Time spent searching: 50 minutes
Still checked out: TW-30-01
```

## The problem

Lost tools cost twice: once in the time spent searching, once in the duplicate purchase. A database does not fix that by itself. Someone has to keep the record true, and the purchasing rule has to consult the record first. The routine needs a check that says where it broke.

## What it does

You keep a CSV log of what happens in the crib: `add`, `checkout`, `return` (with the inspection result), `count` (where a tool was found), `search` (minutes spent), `reconcile`, `approve`, `purchase`, `repair`. `tool-crib check log.csv` replays it and reports:

| Rule | Break in the routine |
|---|---|
| TC-01 | A tool issued that is not in the record |
| TC-02 | A tool issued while marked unfit |
| TC-03 | A return without a checkout |
| TC-04 | A return without an inspection result |
| TC-05 | A tool found on the shelf but missing from the record |
| TC-06 | A tool found somewhere other than the recorded location |
| TC-07 | A purchase or repair before the record was reconciled |
| TC-08 | A purchase or repair without approval |
| TC-09 | A duplicate purchase: a usable unit was in the record |

It totals the two measures that show whether the change works, duplicate purchases and time spent searching, lists tools still checked out, and names rules that fire more than once, which is where the routine or the training needs to change.

## Run the checks

```sh
pip install -e ".[test]" ruff==0.16.9 mypy==2.4.1
ruff check . && ruff format --check .
mypy
pytest -q
```

## Status: alpha

The demo log is invented and marked MODEL. The tool checks the routine as recorded; it cannot see a tool that nobody logged. Comparing months fairly needs similar work: a month of simple jobs is not a fair baseline for a month of hard ones.

## How this was built

Requirements, decision rules and acceptance criteria by Philipp Gandolfi. Implemented with AI coding assistants (Claude, ChatGPT); the model that builds a change never reviews it. Acceptance is based on the tests in this repository.

The review fields this project reports (problem, change, what to check, cost, comparison, review date) follow [progress-test](https://github.com/philipp-gandolfi/progress-test).

## Releases and security

Every release carries the wheel, the source archive, an SBOM and signed build provenance. Verify a download with `gh attestation verify <file> --repo philipp-gandolfi/tool-crib`. Report a security problem privately, see [SECURITY.md](SECURITY.md).

## License

Apache 2.0, see [LICENSE](LICENSE).
