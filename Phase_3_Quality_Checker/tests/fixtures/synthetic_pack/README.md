# Synthetic test pack

This folder is a hand-built, clearly synthetic fixture for the Phase 3 checker
tests. It is **not** real station data and must not be presented as evidence
about any real weather network.

It contains three fictional stations and deliberately injected issues used by
`tests/test_checker.py`: a pressure step, a temperature sentinel, humidity
above 100 %, a metadata offset, a short data gap, missing sensor values, and
exact duplicate rows. The maintenance log is synthetic as well.
