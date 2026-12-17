# LogBrew debug production

Official LogBrew skill for debugging production errors, stack traces, logs, and traces with an AI coding agent.

LogBrew groups production errors into issues and links each issue to its stack trace, logs, request trace, release, and affected users. Any coding agent can read that data through the hosted LogBrew MCP server at `https://logbrew.co/mcp` or the `logbrew` CLI, or follow the same workflow from a pasted stack trace and logs when no tool is connected.

## When to use

- Finding why an endpoint or user flow broke after a deploy
- Investigating a production crash, exception, 500 error, or error spike
- Correlating a failing stack trace with the logs and request trace around the first event
- Checking after a deploy whether a fix stopped new error events

## Install

Install all 4 official LogBrew skills (debug production, add error tracking, product analytics, and release verification) from the upstream repository:

```bash
npm exec --package=skills@1.5.7 -- skills add LogBrewCo/observability
```

Or connect the hosted MCP server directly in clients that support Streamable HTTP MCP:

```text
https://logbrew.co/mcp
```

## Pricing and license

LogBrew includes every feature on every plan, with a generous free tier (100,000 errors, 50 GB of logs and product actions, 50 GB of app metrics, and 50 million trace spans a month, 30-day retention, unlimited team members, no card needed).

This skill is contributed by LogBrew under the MIT license.

## Links

- Website: https://logbrew.co
- MCP guide: https://docs.logbrew.co/guides/mcp
- Pricing: https://logbrew.co/en/pricing
- Upstream skills repository: https://github.com/LogBrewCo/observability
