# API Key Setup — provider keys

The package supports three providers. The end user picks **Provider** in the tool and
supplies a **matching API Key**. The package does **not** contain a key — each customer
supplies their own so usage is billed to their account and no key is baked into a shared
file. Pick **one** provider per run and use its key.

| Provider (`Provider` value) | Where to get a key | Key looks like |
|---|---|---|
| `anthropic` | https://console.anthropic.com → API Keys | `sk-ant-...` |
| `openai` | https://platform.openai.com → API keys | `sk-...` |
| `gemini` | https://aistudio.google.com → Get API key | Google AI Studio key |
| `azure` | your Azure OpenAI / AI Foundry resource → **Keys and Endpoint** | resource `api-key` |

For any provider, make sure the account has **billing / credits** enabled, then create a
key and store it in a password manager (you usually see the full value only once).

**Azure OpenAI / Azure AI Foundry** needs one extra value: set the **API Endpoint (azure)**
Model Argument to your full chat-completions URL, including the **deployment name** and
**api-version**, e.g.
`https://<resource>.openai.azure.com/openai/deployments/<deployment>/chat/completions?api-version=2024-10-21`.
The package sends the key via the `api-key` header automatically (not `Bearer`), and the
deployment lives in the URL — the **Model** field is informational for `azure`.

## Supply the key to the tool

In **Process Text Using AI Model → Model Arguments**:
1. Set **Provider** to `anthropic`, `openai`, `gemini`, or `azure` (or leave the packaged default).
2. Paste the matching key into **API Key**.
3. Optionally set **Model** to a model that provider/key can access.

The key is used only for that run and is not stored in the `.dlpk`.

> **Provider status:** Anthropic is the proven path. OpenAI and Gemini are implemented to
> each provider's current documented PDF-input format but should be smoke-tested with a
> live key before you rely on them. Not every model accepts PDFs, and PDF size limits
> differ by provider — start with a small batch.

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

- You are billed by your provider per token. Boring-log PDFs are image/text-heavy; budget
  accordingly and start with a small batch to gauge cost.
- PDF contents are transmitted to your chosen provider to be processed. Do not use with
  data whose terms prohibit third-party processing.
- Never commit a key to source control or paste it into a shared document.
