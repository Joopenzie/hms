# CI evidence (issue #18)

Workflow: `.github/workflows/ci.yml`. Jobs: `test`, `security`, `metrics`, `image`.

| File | What it shows | Reproduce |
|---|---|---|
| `run_49540524473_feature-18-ci_FAILED.log` | First run: `image` failed because an unquoted ` #17` started a YAML comment and cut the `echo` string. The other 3 jobs passed. | `gh run view 49540524473 --log-failed` |
| `run_49541157898_feature-18-ci.log` | All 4 jobs green on the PR branch: 154 passed, 3 xfailed; coverage 93.80 % (threshold 90 %); mutation smoke 6/6 killed; `FRESH CLONE OK`; bandit no issues; pip-audit 20 known vulnerabilities in 5 packages (report only until #15); radon average CC A (3.14) | `gh run view 49541157898 --log` |
| `branch_protection_master.json` | `master` requires the `test` and `security` checks, a pull request, no force pushes or deletions, enforced for admins | `gh api repos/Joopenzie/hms/branches/master/protection` |

| `run_49542316077_master.log` | First run on `master` after merging PR #33 (commit 3bf36c7): all jobs green; 154 passed, 3 xfailed; coverage 94.02 %; mutation 6/6; `FRESH CLONE OK` | `gh run view 49542316077 --log` |

Generated demo passwords do not appear in the logs: `scripts/fresh_clone_check.sh`
prints them redacted (`grep -c "created, password [^<]"` on the logs returns 0).
