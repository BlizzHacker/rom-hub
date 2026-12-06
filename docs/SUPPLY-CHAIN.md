# Supply Chain & Verification

ROM Hub applies the same supply-chain controls as [ROMarr](https://github.com/BlizzHacker/romarr):

- **Pinned GitHub Actions**: Every workflow action is pinned to a full 40-character commit SHA.
- **Minimal token permissions**: Workflows declare `permissions: read-all` or `contents: read` at the top level and grant write scopes only on the specific job that needs them.
- **Automated scanning**:
  - **CodeQL** static analysis on every push, PR, and weekly schedule.
  - **OSV-Scanner** dependency vulnerability scanning.
  - **Trivy** repository and filesystem vulnerability/misconfiguration scanning.
  - **OpenSSF Scorecard** continuous repository hygiene checks.
  - **Dependabot** automated dependency updates with auto-merge for safe patch and non-major security updates.
- **Release artifacts**: Tagged releases (`v*`) build Python `sdist` and `wheel` artifacts, publish `SHA256SUMS.txt`, and generate GitHub build provenance attestations.
- **Pinned plugin refs**: Every catalog entry pins an explicit git tag or commit hash (`ref` and `download` archive URL).
