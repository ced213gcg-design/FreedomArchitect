# CCC Bug Bounty Toolchain — Authorized Scope Only

**Status:** Candidate execution lane  
**Mission:** Build a reproducible, current, evidence-bound bug-bounty workstation and reporting pipeline without mixing LAB_ONLY tooling into unrestricted targets.

## Scope law

Every target must have a current program policy and explicit in-scope asset list before active testing.

`PROGRAM_POLICY -> SCOPE -> ALLOWED_TECHNIQUES -> RATE_LIMITS -> TEST -> EVIDENCE -> REPORT`

If a technique is not explicitly allowed, treat it as **HOLD**.

## Core tool registry — 2026-11-28 research snapshot

| Tool | Current reference | CCC class | Default bug-bounty use |
|---|---|---|---|
| Sherlock | v0.16.2 | OSINT | Allowed for public username research; verify program relevance |
| Nmap | 7.993 stable | Discovery | Scope-dependent; respect rate/scan restrictions |
| THC Hydra | v9.7 tagged stable; newer master changes exist | Credential testing | **Explicit authorization required**; brute-force/password spraying is commonly prohibited |
| sqlmap | 1.10 stable | Active web testing | Scope-dependent; use only against authorized parameters and rate limits |
| Zphisher | rolling/community phishing kit | Social engineering | **NOT default bug-bounty tooling**; only if a program explicitly authorizes phishing/social engineering |
| Seeker | rolling geolocation/social-engineering utility | Social engineering/privacy | **NOT default bug-bounty tooling**; only in owned lab or explicit program authorization |
| RouterSploit | v3.4.0 tagged | Embedded exploitation | LAB_ONLY unless a program explicitly authorizes exploitation of the exact in-scope device |
| Metasploit Framework | rolling framework | Exploitation | LAB_ONLY / explicit scope; prefer proof-minimizing modules and non-destructive validation |
| Nuclei | v3.11.1 | Template scanner | Scope-dependent; signed/current templates, rate limits, no blind mass scanning |
| Subfinder | v2.16.0 | Passive recon | Preferred early-stage recon |
| httpx | v1.12.0 | HTTP probing | Preferred validation of discovered web assets |
| ffuf | v2.3.0 | Content discovery | Scope-dependent; rate-limit aggressively |

## Preferred CCC bug-bounty stack

### Tier 0 — passive / low-impact
- program-policy parser
- scope normalizer
- subfinder
- Sherlock
- certificate transparency / passive DNS sources
- GitHub code search for public exposures only

### Tier 1 — discovery
- httpx
- Nmap with bounded target/port/rate configuration
- ffuf with conservative rate limits
- Burp Suite / OWASP ZAP for manual validation

### Tier 2 — vulnerability validation
- Nuclei with current signed templates
- sqlmap only for confirmed in-scope injection testing
- custom Python proof-of-concept scripts that minimize impact

### Tier 3 — high-impact / explicit-authorization only
- Hydra
- Metasploit
- RouterSploit

### Tier 4 — social engineering / privacy-invasive
- Zphisher
- Seeker

Tier 4 is **disabled by default**. Bug-bounty programs commonly exclude phishing, credential harvesting, and user-location collection unless they explicitly state otherwise.

## Required evidence per finding

Every report package should contain:
- program name and policy snapshot date
- exact in-scope asset
- allowed-technique basis
- timestamps
- commands/tool versions
- sanitized request/response evidence
- reproduction steps
- impact statement
- proof-minimization note
- remediation suggestion
- report/submission ID
- bounty status
- received payment receipt if awarded

## Tool update policy

1. Pull only from official project repositories or vendor release pages.
2. Pin release/version or commit SHA for reproducibility.
3. Record checksum where upstream publishes one.
4. Run dependency/secret/malware scanning before promoting into CCC.
5. Never auto-update a production testing image mid-engagement.
6. Refresh the research snapshot before each new campaign.

## Accounts

Primary platforms to maintain:
- HackerOne
- Bugcrowd
- Intigriti
- YesWeHack

Platform account creation may require passwords, MFA, CAPTCHAs, identity/tax/payment setup, or acceptance of platform terms. Those are Human Command actions; CCC can automate profile completion and program research after authentication is established.

## Revenue truth

`INVITED != VALIDATED != REPORTED != TRIAGED != ACCEPTED != BOUNTY_AWARDED != PAID`

Only received/reconciled payment is treated as CCC revenue.
