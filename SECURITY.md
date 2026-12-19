# Security

## Reporting a vulnerability

Email **hello@pleosa.com** with the subject "Security". Describe what you found, how to reproduce it and what it affects. Please do not open a public issue for a vulnerability, and do not test against other people's accounts.

## Your API key

- Never paste an API key into an issue, a pull request, a chat or a public repository. Anyone who has it can spend your credits.
- Keep it in an environment variable or a secret manager (the examples here read `PLEOSA_API_KEY`).
- If a key may have leaked, revoke it at once in **Settings -> Developer** on https://www.pleosa.com. A revoked key stops working immediately. Then email hello@pleosa.com and we will look at the account's recent activity with you.
- Use one key per integration, so you can revoke one without breaking the others.

This repository contains documentation and examples only. The service itself is not open source.
