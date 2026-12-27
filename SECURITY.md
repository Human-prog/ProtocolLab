# Security Policy for ProtocolLab

## Overview

ProtocolLab is an open‑source educational platform. This document outlines our security commitments, practices, and procedures for handling sensitive information.

## Handling Secrets

- **Never commit secrets** (API keys, passwords, tokens, certificates) to the repository.
- All secrets are stored in environment variables or `.env` files that are listed in `.gitignore`.
- Use the `keyring` library for secure credential storage on development machines.

## Secrets Management

1. **Local Development**: Use `.env` files that are excluded from version control.
2. **CI/CD**: Secrets are injected via GitHub Actions encrypted secrets (`Settings > Secrets and variables > Actions`).
3. **Production**: Secrets are managed by the hosting platform (e.g., Cloudflare Tunnel credentials) and never stored in code.

## Vulnerability Scanning

- Run `pip-audit` and `npm audit` in CI pipelines.
- Periodic manual review of dependency versions for known CVEs.

## Reporting Security Issues

- If you discover a security vulnerability, please report it via the **Security Advisory** feature on GitHub or email security@protocolab.dev (if a dedicated address is set up).
- All reports are treated confidentially and addressed promptly.

## Secure Coding Practices

- Validate all user inputs.
- Use prepared statements or ORM queries to prevent SQL injection.
- Sanitize file paths to avoid directory traversal.
- Keep dependencies up to date.

## Incident Response

1. **Identify** the issue and assess impact.
2. **Contain** the exposure (e.g., rotate secrets, revoke tokens).
3. **Eradicate** the root cause (patch code, remove vulnerable dependencies).
4. **Recover** by restoring services and notifying affected parties.
5. **Post‑mortem**: Document the incident, lessons learned, and preventive measures.

## Compliance

ProtocolLab adheres to applicable open‑source licensing and privacy regulations (e.g., GDPR) for any data collected during usage.

--- 

*Last updated: 2026‑12‑27*