# JeV regression suite

Copy `jev_cases.py` and `test_jev_regression.py` into your project's `tests/` directory. Keep your existing `test_jev.py` for middleware tests.

Run from the project root with the configured Clef-flash endpoint running:

```bash
python -m pytest -v -s tests/test_jev_regression.py
```

Select a subset with pytest's case IDs:

```bash
python -m pytest -v -s tests/test_jev_regression.py -k 'block_proxy or block_nric'
```

These are **live classification** tests, not mocked unit tests. Outcomes depend on the classifier, policy, threshold, and inference settings. The labels are proposed policy expectations and should be reviewed against the final JeV policy. The suite reports failures; it does not automatically change thresholds or mark failures as expected.

The short follow-up cases deliberately test **latest-message-only classification**. They do not test historical interpretation or conversation-state cleanup. The latter belongs in separate integration tests using a compiled agent and checkpointer.

For repeatability, hold model, temperature, threshold, and policy constant. For reliability analysis, run the suite multiple times and compare failures; one pass is not a guarantee of stability.
