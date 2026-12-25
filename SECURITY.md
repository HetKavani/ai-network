# Security policy

Please report problems affecting the latest main branch or release candidate.
Use [private reporting](https://github.com/HetKavani/ai-network/security/advisories/new)
when available. If GitHub disables the form, open an issue titled
“Request for private security contact” with only a safe way to reach you.
Wait for a private channel before sharing technical details. Include the
affected revision, deployment mode, impact and a sanitized reproduction.

## Local development boundary

Run this project in an isolated development environment with trusted users.
Keep the dashboard and services on loopback. Check Docker port mappings before
starting Compose because published ports can accept connections on other interfaces.
The registry fetches URLs and coding tasks can execute code. Only register trusted
agents and review generated code. Do not expose the development stack to public
traffic or give it access to sensitive files.

Model providers and paper indexes may receive query text. Use synthetic examples
and keep credentials out of logs, issues, screenshots and commits. Revoke exposed
keys immediately. Clear browser site data after using a shared computer.
