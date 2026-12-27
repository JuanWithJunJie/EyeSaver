# Security policy

Security fixes target the current development branch and the latest release.

## Private reports

Use [Report a vulnerability](https://github.com/study8677/EyeSaver/security/advisories/new)
when available. If private reporting is unavailable, open an issue requesting a
private contact channel without disclosing details. Keep sensitive information,
personal configuration, local paths and logs out of public issues.

Include the affected version, operating system, observed impact and a minimal
reproduction using synthetic data. Please allow time for investigation and a
fix before publishing details.

## Local data and distribution

EyeSaver stores preferences and counts in plain text under the current user's
home directory. Keep that directory private. Run one instance per profile.
Atomic replacement protects against incomplete writes. Independent instances
can still overwrite each other's changes. Back up the file before editing it.

Use the project's release page or build from a trusted checkout with the
locked dependencies. CI runs with read-only repository access. Only the tag
publication job has permission to write releases.
