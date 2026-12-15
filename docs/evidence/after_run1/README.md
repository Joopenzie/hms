# First "after" metrics run (#20)

Raw output of `bash scripts/metrics.sh docs/evidence/after <python 3.12>` on master
3309334 (v2.0.0) plus the release evidence commit; `environment.txt` has the exact
commit. It was moved here unchanged before any fix was made.

It showed two success criteria not met (governance.md section 3):

- SC2 bandit High/Medium = 0/0: 1 Medium (B608, `hms/cli.py:170`).
- SC9 pylint >= 8.0: 7.66.

The fixes made in response are separate commits on the #20 branch, and the final
run is in `docs/evidence/after/`. `docs/evaluation.md` reports both runs.
