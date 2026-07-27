# Security

Report vulnerabilities by [opening an issue](https://github.com/seanpham99/webclaw-local/issues) or emailing the maintainer.

Do not share the 9Router API key. The `.env` file is git-ignored — never commit it.

The adapter binds to `0.0.0.0` by design (Docker host networking). Restrict access via firewall if running on a shared network.
