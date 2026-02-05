# LLM Provider Guide

This application supports multiple LLM providers with easy switching between them.

## Supported Providers

### 1. Google Gemini (Default)
- **Free Tier**: 15 requests/min, 1,500 requests/day
- **Models**: gemini-2.0-flash, gemini-1.5-flash
- **Get API Key**: https://aistudio.google.com/app/apikey

### 2. OpenRouter
- **Free Models Available**: Many free models including Gemini, Llama, etc.
- **Pay-per-use**: Affordable pricing for premium models
- **Models**: 100+ models from various providers
- **Get API Key**: https://openrouter.ai/keys

## Quick Setup

### Using OpenRouter (Recommended when Gemini quota is exhausted)

1. **Get an OpenRouter API Key**
   - Visit: https://openrouter.ai/keys
   - Sign up and create a new API key
   - Copy the key

2. **Update .env file**
   ```bash
   # Set provider to openrouter
   LLM_PROVIDER=openrouter

   # Add your OpenRouter API key
   OPENROUTER_API_KEY=sk-or-v1-your-key-here

   # Optional: Change models (see available models below)
   OPENROUTER_MODEL_FAST=google/gemini-2.0-flash-exp:free
   OPENROUTER_MODEL_PRO=google/gemini-2.0-flash-exp:free
   ```

3. **Restart the backend**
   ```bash
   docker-compose restart backend
   ```

### Using Google Gemini

1. **Get a Gemini API Key**
   - Visit: https://aistudio.google.com/app/apikey
   - Create a new API key
   - Copy the key

2. **Update .env file**
   ```bash
   # Set provider to gemini
   LLM_PROVIDER=gemini

   # Add your Gemini API key
   GOOGLE_API_KEY=AIzaSy...your-key-here
   ```

3. **Restart the backend**
   ```bash
   docker-compose restart backend
   ```

## Switching Between Providers

Just change `LLM_PROVIDER` in your `.env` file and restart:

```bash
# Switch to OpenRouter
LLM_PROVIDER=openrouter

# Switch to Gemini
LLM_PROVIDER=gemini
```

Then restart:
```bash
docker-compose restart backend
```

## Available OpenRouter Models

### Free Models (No cost)
```bash
# Google Gemini (Free)
OPENROUTER_MODEL_FAST=google/gemini-2.0-flash-exp:free
OPENROUTER_MODEL_PRO=google/gemini-2.0-flash-exp:free

# Meta Llama (Free)
OPENROUTER_MODEL_FAST=meta-llama/llama-3.2-3b-instruct:free
OPENROUTER_MODEL_PRO=meta-llama/llama-3.1-8b-instruct:free

# Microsoft Phi (Free)
OPENROUTER_MODEL_FAST=microsoft/phi-3-mini-128k-instruct:free
OPENROUTER_MODEL_PRO=microsoft/phi-3-medium-128k-instruct:free
```

### Paid Models (High Quality)
```bash
# GPT-4 Turbo
OPENROUTER_MODEL_PRO=openai/gpt-4-turbo

# Claude 3.5 Sonnet
OPENROUTER_MODEL_PRO=anthropic/claude-3.5-sonnet

# Gemini Pro
OPENROUTER_MODEL_PRO=google/gemini-pro-1.5
```

Browse all models: https://openrouter.ai/models

## Testing Your Setup

Run the test script to verify your configuration:

```bash
# Test current provider
python backend/test_llm_provider.py

# Test specific provider
python backend/test_llm_provider.py --provider gemini
python backend/test_llm_provider.py --provider openrouter
```

## Troubleshooting

### "Quota exceeded" with Gemini
- **Solution**: Switch to OpenRouter
- Free tier resets daily
- Or upgrade to paid Gemini plan

### "Invalid API key" with OpenRouter
- Check key format: `sk-or-v1-...`
- Verify key is active at https://openrouter.ai/keys
- Make sure you copied the entire key

### "Model not found"
- Check model name spelling
- Verify model exists at https://openrouter.ai/models
- Some models require credits

### Backend not picking up changes
- Always restart: `docker-compose restart backend`
- Check logs: `docker-compose logs backend`
- Verify .env is in the root directory

## Cost Comparison

| Provider | Free Tier | Paid Pricing | Best For |
|----------|-----------|--------------|----------|
| **Gemini** | 1,500 req/day | $0.075/1M tokens | Development, Testing |
| **OpenRouter (Free models)** | Varies by model | Free | Development, High volume |
| **OpenRouter (Premium)** | None | Pay-per-use | Production, Quality responses |

## Recommended Setup

**For Development**:
```bash
LLM_PROVIDER=openrouter
OPENROUTER_MODEL_FAST=google/gemini-2.0-flash-exp:free
OPENROUTER_MODEL_PRO=google/gemini-2.0-flash-exp:free
```

**For Production**:
```bash
LLM_PROVIDER=openrouter
OPENROUTER_MODEL_FAST=google/gemini-2.0-flash-exp:free
OPENROUTER_MODEL_PRO=anthropic/claude-3.5-sonnet
```

**For Testing Gemini**:
```bash
LLM_PROVIDER=gemini
GOOGLE_API_KEY=your_key
```

## Advanced: Per-Tenant Provider Override

You can implement per-tenant provider selection by modifying the LLM factory:

```python
# In src/services/llm_provider.py
def get_llm(tenant_id: str = None, model_type: str = "fast"):
    # Check tenant-specific provider in database
    if tenant_id:
        tenant_provider = get_tenant_provider(tenant_id)
        if tenant_provider:
            # Use tenant's preferred provider
            pass
    # Fall back to default provider
    return get_llm_for_provider(settings.LLM_PROVIDER)
```

This allows different tenants to use different LLM providers!
