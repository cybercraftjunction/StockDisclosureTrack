# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability, please report it responsibly.

**Do NOT open a public GitHub issue for security vulnerabilities.**

### Recommended: GitHub Security Advisories

The preferred method for reporting security vulnerabilities is through [GitHub Security Advisories](https://github.com/cybercraftjunction/StockDisclosureTrack/security/advisories/new).

This provides a private, secure channel for discussing and addressing vulnerabilities.

### What to Include

- Description of the vulnerability
- Steps to reproduce
- Potential impact
- Suggested fix (if any)

### Response Timeline

- **Acknowledgment:** Within 48 hours
- **Initial assessment:** Within 1 week
- **Fix or mitigation:** Within 30 days (depending on severity)

## Security Measures

- API key authentication for admin endpoints
- Rate limiting on all endpoints
- CORS configuration
- Input validation via Pydantic
- No secrets in codebase (all via environment variables)

## Scope

This security policy applies to the latest release of DisclosureTrack.
