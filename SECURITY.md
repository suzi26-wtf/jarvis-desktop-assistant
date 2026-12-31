# Security Policy

## Secrets

Never commit:

- `.env`
- API keys
- OAuth client secrets
- access tokens

If a secret is accidentally committed, revoke it immediately and remove it from Git history.

## OS command execution

JARVIS intentionally uses an allowlist for application launching. Do not replace this with direct execution of LLM-generated shell commands.

## Reporting

For a public portfolio repository, report security issues privately to the repository owner rather than opening an issue containing exploit details.
