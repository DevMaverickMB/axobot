# NVIDIA LLM Provider Setup Guide

## Overview

NVIDIA provides a generous free tier with **10,000 requests** to their API catalog, making it an excellent alternative to Gemini and OpenRouter. This guide will help you set up and use NVIDIA's LLM models with AxoBot.

## Why NVIDIA?

| Provider | Free Tier Limit | Renewal Period | API Type |
|----------|----------------|----------------|----------|
| **Gemini** | Rate-limited (generous) | **Daily resets** ✅ | Native Google API |
| **NVIDIA** | 5K-10K credits | **Unclear** ⚠️ | OpenAI-compatible |
| OpenRouter | 50 requests/day | Daily resets | OpenAI-compatible |

**Important**: NVIDIA credits may be a **one-time allocation** that expires rather than a renewable daily/monthly quota. The exact renewal policy is not clearly documented. Use NVIDIA for initial testing and development, but consider Gemini for production use due to its predictable daily quotas.

## Getting Your NVIDIA API Key

1. Visit [https://build.nvidia.com](https://build.nvidia.com)
2. Sign in or create an NVIDIA account
3. Navigate to [Discover Models](https://build.nvidia.com/explore/discover)
4. Click **Get API Key**
5. Click **Generate Key**
6. Click **Copy Key** (it starts with `nvapi-`)
7. Save your API key securely

## Configuration

### Step 1: Update Your `.env` File

Add these lines to your `backend/.env` file:

```bash
# LLM Provider Selection
LLM_PROVIDER=nvidia

# NVIDIA Configuration
NVIDIA_API_KEY=nvapi-your-actual-api-key-here
NVIDIA_MODEL_FAST=nvidia/nemotron-3-nano-30b-a3b
NVIDIA_MODEL_PRO=nvidia/nemotron-3-nano-30b-a3b
```

### Step 2: Restart Your Backend

```bash
# If using Docker
docker-compose restart backend

# If running locally
# Stop the server (Ctrl+C) and restart
uvicorn src.main:app --reload
```

## Testing Your Configuration

Run the test script to verify your NVIDIA provider is working:

```bash
cd backend
python test_llm_provider.py --provider nvidia
```

Expected output:
```
============================================================
PROVIDER INFORMATION
============================================================
provider            : nvidia
name                : NVIDIA
fast_model          : nvidia/nemotron-3-nano-30b-a3b
pro_model           : nvidia/nemotron-3-nano-30b-a3b
api_key_set         : True

============================================================
TESTING FAST MODEL
============================================================
✓ Created LLM instance: ChatOpenAI

Sending test message: 'Say hello in one sentence'

✅ SUCCESS! Response:
   Hello! How can I assist you today?

============================================================
✅ ALL TESTS PASSED!
============================================================
```

## Available NVIDIA Models

You can use different models by changing the `NVIDIA_MODEL_FAST` and `NVIDIA_MODEL_PRO` settings. Here are some popular options:

### Recommended Models

- `nvidia/nemotron-3-nano-30b-a3b` - Fast, efficient, 1M token context
- `meta/llama-3.3-70b-instruct` - Meta's Llama 3.3 (70B parameters)
- `mistralai/mixtral-8x7b-instruct-v0.1` - Mixtral MoE model
- `google/gemma-2-9b-it` - Google's Gemma 2 (9B parameters)

### Changing Models

Edit your `.env` file:

```bash
# Use different models for fast vs pro tasks
NVIDIA_MODEL_FAST=nvidia/nemotron-3-nano-30b-a3b
NVIDIA_MODEL_PRO=meta/llama-3.3-70b-instruct
```

## Technical Details

### API Endpoint

NVIDIA uses an OpenAI-compatible API:
- Base URL: `https://integrate.api.nvidia.com/v1`
- Compatible with LangChain's `ChatOpenAI` class
- Supports streaming responses

### Implementation

The NVIDIA provider is implemented in:
- [backend/src/services/llm_provider.py:137](backend/src/services/llm_provider.py#L137-L160) - `_get_nvidia_llm()` function
- [backend/src/core/config.py:86](backend/src/core/config.py#L86-L88) - Configuration settings

### Rate Limits & Credits

- **Initial Credits**: 5,000-10,000 credits (varies by account)
- **Rate Limit**: 40 requests per minute
- **Credit Renewal**: **Not clearly documented** - may be one-time allocation
- **Expiration**: Credits may expire after a certain period
- **Request More**: Additional credits (+4,000) may be available through build.nvidia.com
- **After Credits Exhausted**: Upgrade to paid tier or switch to another provider

**Note**: Unlike OpenRouter's daily 50-request quota that resets daily, NVIDIA's credit system and renewal policy is not clearly documented. Check your credit balance at [build.nvidia.com](https://build.nvidia.com) regularly.

## Troubleshooting

### Error: "NVIDIA_API_KEY is required"

**Solution**: Ensure your `.env` file has the API key set:
```bash
NVIDIA_API_KEY=nvapi-your-actual-key-here
```

### Error: "API key is invalid"

**Possible causes**:
1. API key copied incorrectly (missing characters)
2. API key expired or revoked
3. Account issues

**Solution**: Generate a new API key at [build.nvidia.com](https://build.nvidia.com)

### Error: "Model not found"

**Solution**: Verify the model name is correct. Check available models at:
[https://build.nvidia.com/explore/discover](https://build.nvidia.com/explore/discover)

### Quota Exceeded

**Solution**:
- Check your usage at [build.nvidia.com](https://build.nvidia.com)
- Switch to another provider temporarily:
  ```bash
  LLM_PROVIDER=gemini  # or openrouter
  ```
- Consider upgrading to a paid tier

## Switching Between Providers

You can easily switch between providers by changing one line in `.env`:

```bash
# Use NVIDIA
LLM_PROVIDER=nvidia

# Or use Gemini
LLM_PROVIDER=gemini

# Or use OpenRouter
LLM_PROVIDER=openrouter
```

No code changes needed! The system automatically uses the configured provider.

## Monitoring Usage

To track your NVIDIA API usage:

1. Visit [build.nvidia.com](https://build.nvidia.com)
2. Navigate to your dashboard
3. Check "API Usage" section
4. Monitor requests remaining

## Best Practices

1. **Use Fast Model for Simple Tasks**: Query rewriting, intent classification
2. **Use Pro Model for Complex Tasks**: RAG responses, detailed answers
3. **Monitor Usage**: Check remaining requests periodically
4. **Have Backup**: Configure Gemini or OpenRouter as fallback
5. **Test Before Deploy**: Always run `test_llm_provider.py` after changes

## Support

- **NVIDIA Developer Forums**: [forums.developer.nvidia.com](https://forums.developer.nvidia.com)
- **API Documentation**: [docs.api.nvidia.com](https://docs.api.nvidia.com)
- **Model Cards**: [build.nvidia.com](https://build.nvidia.com)

## References

- [NVIDIA API Catalog](https://build.nvidia.com/explore/discover)
- [Nemotron 3 Nano Model Card](https://build.nvidia.com/nvidia/nemotron-3-nano-30b-a3b/modelcard)
- [NVIDIA NIM Documentation](https://docs.nvidia.com/nim/large-language-models/latest/getting-started.html)
