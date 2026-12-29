# Nova IA Ultra Server

FastAPI backend with Gemini, OpenAI, and Claude provider adapters.

## Deploy on Render

1. Create a GitHub repository named `NovaIAUltra-Server`.
2. Upload **all files and folders inside this ZIP** to the repository root (not the ZIP itself).
3. In Render, choose **New + → Blueprint**, connect GitHub, and select this repository.
4. Render reads `render.yaml`. Add provider API keys in the Render environment settings.
5. After deployment, open `https://YOUR-SERVICE.onrender.com/health`.

## Environment variables

- `GEMINI_API_KEY`
- `OPENAI_API_KEY`
- `ANTHROPIC_API_KEY`
- Optional model names: `GEMINI_MODEL`, `OPENAI_MODEL`, `CLAUDE_MODEL`

Never commit API keys to GitHub or put them in the Android app.

## API

`POST /chat`

```json
{
  "message": "Hello",
  "provider": "auto",
  "system": "You are Nova IA Ultra.",
  "history": []
}
```

`provider` can be `auto`, `gemini`, `openai`, or `claude`. In auto mode the server tries providers in that order. If one provider fails, it tries the next one.

`GET /health` reports whether environment variables are present; it does not verify that keys are valid.

## Important

This is a starter backend, not a deployed service. Provider usage may incur charges and is subject to each provider's account limits and terms. Before public production use, add authentication, rate limiting, stricter CORS, request logging with secrets redacted, and abuse protection.
