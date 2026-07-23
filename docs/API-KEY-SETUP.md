# API Key Setup — Anthropic Claude

The package does **not** contain an API key. Each customer supplies their own so usage
is billed to their account and the key is never baked into a shared file.

## Get a key

1. Sign in at **https://console.anthropic.com** (create an organization if needed).
2. Ensure the workspace has **billing / credits** enabled.
3. Go to **API Keys → Create Key**. Copy the value (starts with `sk-ant-...`).
   You only see the full value once — store it in a password manager.

## Supply the key to the tool

In **Process Text Using AI Model → Model Arguments → Claude API Key**, paste the key.
That's it — it is used only for that run and is not stored in the `.dlpk`.

The key is accepted under any of these Model Argument names (first non-empty wins),
which is useful if you script the tool:
`ai_connection_file` (the "Claude API Key" field), `claude_api_key`,
`anthropic_api_key`, or `api_key`.

## Which model to use

The package default is **`claude-sonnet-4-6`** with fallback **`claude-haiku-4-5`** —
a good cost/quality balance for high-volume PDF extraction. To change it for a run, set
the **Claude Model** Model Argument to a valid model id, for example:

| Model id | When |
|---|---|
| `claude-sonnet-4-6` | Default — strong extraction at moderate cost |
| `claude-haiku-4-5` | Fastest / cheapest; large batches, simpler logs |
| `claude-opus-4-8` | Hardest / densest logs where accuracy matters most |

> Note: `claude-opus-4-8` and `claude-sonnet-5` **reject sampling parameters**. The
> package already omits `temperature` when it is `null`, but the bundled default sets
> `temperature: 0.0` (valid for Sonnet 4.6 / Haiku 4.5). If you rebuild a variant whose
> default model is Opus 4.8 / Sonnet 5, set `"temperature": null` in
> `config/settings.json`. See [UPDATING.md](UPDATING.md).

## Cost & privacy

- You are billed by Anthropic per token. Boring-log PDFs are image/text-heavy; budget
  accordingly and start with a small batch to gauge cost.
- PDF contents are transmitted to Anthropic to be processed. Do not use with data whose
  terms prohibit third-party processing.
- Never commit a key to source control or paste it into a shared document.
