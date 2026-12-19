# Pleosa MCP server

[![mcptry](https://mcptry.com/badge/com.pleosa/mcp)](https://mcptry.com/servers/com.pleosa/mcp)

Documentation and examples for the [Pleosa](https://www.pleosa.com) MCP server. Pleosa's Developer API is also available as a remote [Model Context Protocol](https://modelcontextprotocol.io) server, so an AI assistant or agent in an MCP client can look up prices, start generations (images, product video ads, voiceovers, illustrated books and comics, short films), follow them as background jobs, cancel them and check the account's credits, on your API key. Every tool call runs the same code as the matching REST endpoint, so prices, limits and safety checks are the REST API's.

This repository holds documentation and examples only. It does not contain the service's source code.

## Endpoint

| | |
|---|---|
| Server URL | `https://www.pleosa.com/api/v1/mcp` |
| Registry name | `com.pleosa/mcp` |
| Transport | Streamable HTTP: JSON-RPC 2.0 messages by `POST`, answered in JSON. Stateless: there is no session to open or keep. |
| Authentication | `Authorization: Bearer YOUR_API_KEY` |
| Protocol versions | 2026-07-28, and the `initialize` handshake of 2025-11-25, 2025-06-18, 2025-03-26 and 2024-11-05 |

<!-- LEAD: verify after MCP-OPEN deploy -->
Listing the tools needs no key: `initialize` and `tools/list` work without an `Authorization` header. Every tool call needs your API key.

## Get an API key

Create a key under **Settings -> Developer** on [pleosa.com](https://www.pleosa.com/developers). The Developer API is included with every paid plan (Lite, Starter, Pro and Studio, and Teams and Agency plans) and with any account that has bought a credit pack, with or without a plan. If an account has neither a paid plan nor a credit pack (a refunded or charged-back pack does not count), its keys stop working (`403 plan_required`).

A key is shown once, when you create it: copy it straight away. You can have up to 10 keys, and you can revoke any of them in Settings -> Developer; a revoked key stops working immediately. Keep keys on the server, in an environment variable or a secret manager, never in browser code or a public repository.

## Quick start

Add the server to your MCP client's configuration. The common shape is:

```json
{
  "mcpServers": {
    "pleosa": {
      "url": "https://www.pleosa.com/api/v1/mcp",
      "headers": { "Authorization": "Bearer YOUR_API_KEY" }
    }
  }
}
```

Clients differ in how they name these fields (some also ask for `"type": "http"`), so check your client's own documentation. What matters is the URL and the `Authorization` header. Where your client can read the key from an environment variable or its own secret store, keep it there rather than in the file.

Then ask your assistant to call `list_capabilities` first: it returns each capability's input fields as a JSON Schema and its price in credits today.

To try the protocol by hand, see [`examples/`](examples/): [curl](examples/curl.sh), [Node.js](examples/node.mjs) and [Python](examples/python_example.py). Each reads the key from the `PLEOSA_API_KEY` environment variable.

Web pages on other sites cannot call the endpoint (such requests are refused with 403): an API key belongs on a server.

## Tools

| Tool | What it does | Read-only |
|---|---|---|
| `list_capabilities` | Each capability you can generate: its input fields as a JSON Schema, its price in credits at today's prices, what a finished job's result holds, and whether it is available right now. | Yes |
| `generate` | Starts a paid generation as a job and answers straight away with its `job_id`, status `processing` and the credits charged. Takes `capability`, `input` (that capability's fields) and an optional `idempotency_key`. | No |
| `get_job` | The state of a job: `processing`, `succeeded` (the result holds the addresses of the finished files) or `failed` (the error says why; `credits_charged` is what was kept, 0 when everything was refunded). | Yes |
| `cancel_job` | Stops a running book, film or long voiceover: no further step starts and nothing more is charged. Cancelling a job that already ended changes nothing. | No |
| `get_account` | The account behind the key: its plan, the credits in the wallet that `generate` charges (`personal` or `team`; there is never a fallback to the other wallet) and whether the account is on a team. | Yes |
| `list_app_tools` | Lists the Pleosa app's own tools that `run_app_tool` can run (for example Background Remover, AI Image Upscaler, Social Caption Generator): input fields, file fields, price in credits, and whether a tool is paused. Free. | Yes |
| `run_app_tool` | Runs one of the app's tools on your account and waits for the finished result, at the same price as in the app. Needs an `idempotency_key`. Can take up to the tool's `max_seconds` (at most 280 s), so set your client's request timeout accordingly. | No |

`list_app_tools` and `run_app_tool` appear in `tools/list` only while Pleosa has app tools switched on for the API; if they are missing from the list, they are not available yet.

A tool answers with the matching REST endpoint's own JSON, as text and, for clients on protocol 2025-06-18 or later, as `structuredContent`. A refused call is a tool result with `isError: true` carrying the endpoint's `error` and `code`, plus its `http_status`. Branch on `code`, as with the REST API.

## Capabilities

`generate` takes one of these capability ids. The exact input fields and today's price for each come from `list_capabilities`.

| Capability | Makes |
|---|---|
| `text-to-image` | An image from a text prompt |
| `product-commercial` | A short video ad from a product photo and a direction, with an optional voiceover |
| `voiceover` | Speech from your text, in a stock voice or one of your own Voice Vault voices; long scripts are voiced as one job |
| `storybook` | A whole illustrated book or comic: story, characters, print-ready pages and optional narration |
| `movie` | A short film from a brief or a Movie Director project, cut into one MP4 with sound |

Through MCP, `generate` always starts a job: you follow it with `get_job`. Your Brand Vault is applied to images, product videos and films unless you send `apply_brand: false` in `input`.

## Credits and refunds

Every tool call is billed in credits from the account's wallet (listing the tools is free), at the same prices as the app; every answer says how many credits were charged. See [pricing](https://www.pleosa.com/pricing) for plans and credit packs.

- An image, a product video or a voiceover is charged when the request is accepted.
- A book holds the most it can cost and keeps only what it delivers. A film is charged step by step as it is made.
- Credits for work that fails come back automatically, except when an AI provider's own safety system refused the request and charged for the attempt. The error then says so (`provider_safety_charged`) and those credits are kept.
- The `movie` capability and the app tools accept `max_credits`, a cap on what a job may charge in all. A film whose estimate is over it is refused before it starts, with nothing charged; a step that would take a film past the cap is not charged and the film ends there.
- Send an `idempotency_key` with every `generate` call and reuse the same value when you retry that call: a retry returns the same job and is never charged twice. Keys are 1 to 255 visible characters with no spaces, and are kept for 24 hours.

Usage is charged to the workspace your account is working in (your personal credits, or your team's if you have switched to the team workspace). `get_account` tells you which one is in use.

## Jobs

1. Call `generate`. It answers at once with a `job_id`, status `processing` and `credits_charged`.
2. Call `get_job` every few seconds until the status is no longer `processing`.
3. On `succeeded`, `result` holds the addresses of the finished files. They are hosted files: download what you need and store it yourself.
4. To stop a book, film or long voiceover that is still being made, call `cancel_job`. A book gives back the credits of everything it had not delivered; a film keeps only what it had already made; a long voiceover refunds every part not voiced yet and joins the voiced ones into its file. An image, a product video or a single voiceover take cannot be cancelled: it finishes, or is refunded, by itself.

How long a job may run: an image, a product video or a single voiceover take 20 minutes; a book or a film 6 hours. When a job runs out of time, what it did not deliver is refunded automatically (with the same provider safety exception as above).

When a result carries an `attribution` (its text and a link), show it with that result.

## AI labels and Content Credentials

Files made through the API are labelled as AI-made in the same way as in the app: pictures carry Content Credentials, and a video carries a visible AI label. A book's `result.book.ai_generated` marks its words and pictures as AI-made: keep it with them. Anyone can check a file for Pleosa Content Credentials at [pleosa.com/verify](https://www.pleosa.com/verify).

## Limits and errors

| Limit | Value |
|---|---|
| Background jobs at once, per account | 5 (a film counts once) |
| Films | 2 at once and 10 a day, unless raised for the account |
| Generation requests | 120 a minute per account |
| Read requests (for example polling `get_job`) | 300 a minute per account |
| Request body | 64 KB (a voiceover's may be up to 384 KB) |

Every REST error is JSON `{ "error": "message for a person", "code": "stable_identifier" }`; over MCP the same `error` and `code` come back in the tool result. Common codes:

| Status | `code` | Meaning |
|---|---|---|
| 401 | `missing_api_key`, `invalid_api_key` | No key, or a wrong or revoked key |
| 402 | `insufficient_credits` | Not enough credits in the wallet in use; nothing was charged |
| 403 | `plan_required` | The account has neither a paid plan nor a credit pack |
| 400 | `invalid_request`, `content_blocked` | A field is wrong, or the safety checks refused the request; nothing was charged |
| 409 | `idempotency_key_in_use` | The first request with this key is still running; retry after `Retry-After` seconds |
| 422 | `provider_safety_charged` | The model provider refused the request under its own safety rules and charged for the attempt |
| 429 | `rate_limited`, `too_many_active_jobs` | Slow down; wait for `Retry-After` seconds |
| 451 | `region_blocked` | Paid AI is not available from the country the request came from; the MCP server refuses every request there, so cancel with the REST endpoint |
| 503 | `paused`, `tool_paused`, `unavailable` | Temporarily unavailable; nothing was charged; retry later |

The full list, with status codes, is in the [OpenAPI spec](https://www.pleosa.com/api/v1/openapi.json) and the [developer docs](https://www.pleosa.com/developers#errors-limits). Some capabilities (voiceover, storybook and movie) and the app tools also require that the account has accepted the current Terms of Service on the website (`409 terms_update_required`).

## REST API

The same API is available as plain REST (`POST /api/v1/generate`, `GET /api/v1/jobs/{job_id}`, `POST /api/v1/jobs/{job_id}/cancel`, `GET /api/v1/account`), with optional signed webhooks for finished jobs. The whole API is one OpenAPI 3.1 document, no key needed: <https://www.pleosa.com/api/v1/openapi.json>. Import it into Postman or Insomnia, or generate a client from it. Within `/api/v1` Pleosa only adds things; anything that could break an integration ships as a new version.

## Links

- Developer docs: <https://www.pleosa.com/developers> (MCP section: <https://www.pleosa.com/developers#mcp>)
- Pricing: <https://www.pleosa.com/pricing>
- Terms: <https://www.pleosa.com/legal/terms>
- Support: hello@pleosa.com
- Security reports: see [SECURITY.md](SECURITY.md)

## License

The documentation and examples in this repository are released under the [MIT License](LICENSE). The Pleosa service is governed by its [Terms](https://www.pleosa.com/legal/terms).
