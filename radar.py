import json
import os
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone

UA = "Mozilla/5.0 (compatible; FreeAIRadar/1.0; +https://github.com/kmanoj30340-dev/free-ai-radar)"

PROVIDERS = [
    {"name": "Groq", "url": "https://api.groq.com/openai/v1/models", "auth_expected": True, "free_tier": "High-speed LPU free tier", "link": "https://console.groq.com"},
    {"name": "Google Gemini API", "url": "https://generativelanguage.googleapis.com/v1beta/models", "auth_expected": True, "free_tier": "Generous free RPM/RPD", "link": "https://aistudio.google.com"},
    {"name": "OpenRouter", "url": "https://openrouter.ai/api/v1/models", "auth_expected": False, "free_tier": "Dozens of $0 free models", "link": "https://openrouter.ai"},
    {"name": "Mistral AI", "url": "https://api.mistral.ai/v1/models", "auth_expected": True, "free_tier": "Free Experiment tier", "link": "https://console.mistral.ai"},
    {"name": "Cerebras", "url": "https://api.cerebras.ai/v1/models", "auth_expected": True, "free_tier": "Ultra-fast free tier", "link": "https://cloud.cerebras.ai"},
    {"name": "SambaNova", "url": "https://api.sambanova.ai/v1/models", "auth_expected": True, "free_tier": "Free Llama/DeepSeek API", "link": "https://cloud.sambanova.ai"},
    {"name": "Hugging Face", "url": "https://huggingface.co/api/models?sort=trendingScore&limit=1", "auth_expected": False, "free_tier": "Free Inference Providers", "link": "https://huggingface.co"},
    {"name": "Pollinations AI", "url": "https://text.pollinations.ai/models", "auth_expected": False, "free_tier": "100% Free, No API Key", "link": "https://pollinations.ai"},
]

def fetch_json(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="ignore"))

def ping_provider(p):
    req = urllib.request.Request(p["url"], headers={"User-Agent": UA})
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            ms = int((time.perf_counter() - t0) * 1000)
            return {"status": "UP", "code": resp.status, "latency_ms": ms}
    except urllib.error.HTTPError as e:
        ms = int((time.perf_counter() - t0) * 1000)
        if p["auth_expected"] and e.code in (400, 401, 403):
            return {"status": "UP", "code": e.code, "latency_ms": ms}
        return {"status": "DEGRADED" if e.code < 500 else "DOWN", "code": e.code, "latency_ms": ms}
    except Exception:
        ms = int((time.perf_counter() - t0) * 1000)
        return {"status": "DOWN", "code": 0, "latency_ms": ms}

def fmt_ctx(n):
    if not n:
        return "N/A"
    if n >= 1_000_000:
        return f"{round(n / 1_000_000, 1)}M"
    if n >= 1000:
        return f"{round(n / 1000)}K"
    return str(n)

def get_openrouter_free_models():
    try:
        data = fetch_json("https://openrouter.ai/api/v1/models", timeout=20).get("data", [])
        free = []
        for m in data:
            pr = m.get("pricing") or {}
            try:
                p_in = float(pr.get("prompt", 1))
                p_out = float(pr.get("completion", 1))
            except (ValueError, TypeError):
                continue
            if p_in == 0.0 and p_out == 0.0:
                free.append({
                    "id": m.get("id", ""),
                    "name": m.get("name", m.get("id", "")),
                    "context_length": m.get("context_length") or 0,
                })
        free.sort(key=lambda x: x["context_length"], reverse=True)
        return free
    except Exception:
        return []

def get_hf_trending():
    try:
        data = fetch_json("https://huggingface.co/api/models?sort=trendingScore&limit=10", timeout=15)
        out = []
        for m in data[:10]:
            out.append({
                "id": m.get("id", ""),
                "likes": m.get("likes", 0),
                "downloads": m.get("downloads", 0),
                "pipeline_tag": m.get("pipeline_tag") or "general",
            })
        return out
    except Exception:
        return []

def main():
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    provider_results = []
    for p in PROVIDERS:
        res = ping_provider(p)
        provider_results.append({**p, **res})

    free_models = get_openrouter_free_models()
    hf_models = get_hf_trending()
    up_count = sum(1 for x in provider_results if x["status"] == "UP")

    os.makedirs("api", exist_ok=True)
    with open("api/status.json", "w", encoding="utf-8") as f:
        json.dump({
            "updated_at": now_utc,
            "providers_up": up_count,
            "providers_total": len(provider_results),
            "free_models_count": len(free_models),
            "providers": provider_results,
            "hf_trending": hf_models,
        }, f, indent=2)

    with open("api/free_models.json", "w", encoding="utf-8") as f:
        json.dump({
            "updated_at": now_utc,
            "count": len(free_models),
            "models": free_models,
        }, f, indent=2)

    host = "https://" + "img.shields.io/badge/"
    ts_safe = now_utc.replace(" ", "%20").replace("-", "--")
    b1 = "![Updated]" + "(" + host + "Auto--Updated-" + ts_safe + "-00c853?style=flat-square)"
    b2 = "![Providers]" + "(" + host + f"Providers%20Online-{up_count}%2F{len(provider_results)}-2979ff?style=flat-square)"
    b3 = "![Free Models]" + "(" + host + f"Live%20$0%20Models-{len(free_models)}-ff6d00?style=flat-square)"
    lines = [
        "# ⚡ Free AI Radar — Live Free LLM APIs & Models Tracker",
        "",
        f"{b1} {b2} {b3}",
        "",
        "> **Zero-maintenance, live-monitored directory of free AI APIs, real-time gateway latency, and working `$0/1M token` LLM models.** Updated automatically every 6 hours via GitHub Actions.",
        "",
        "⭐ **Star this repo** to bookmark live free AI endpoints & JSON feeds.",
        "",
        "## 📡 Live Free-Tier AI Providers Status",
        "",
        "| Provider | Status | Latency | Free Tier | Link |",
        "| :--- | :---: | :---: | :--- | :---: |",
    ]
    for p in provider_results:
        badge = "🟢 UP" if p["status"] == "UP" else ("🟡 CHECK" if p["status"] == "DEGRADED" else "🔴 DOWN")
        lines.append(f"| **{p['name']}** | {badge} | `{p['latency_ms']} ms` | {p['free_tier']} | [Get Key]({p['link']}) |")

    lines += [
        "",
        f"## 🆓 Live $0 Free LLM Models (Top {min(len(free_models), 30)} of {len(free_models)} via OpenRouter)",
        "",
        "| Model Name | Model ID (Copy-Paste) | Context |",
        "| :--- | :--- | :---: |",
    ]
    for m in free_models[:30]:
        name = m["name"].replace("|", "-")
        lines.append(f"| {name} | `{m['id']}` | `{fmt_ctx(m['context_length'])}` |")

    lines += [
        "",
        "## 🔥 Top 10 Trending Open-Weight Models (Hugging Face)",
        "",
        "| Model | Task | Likes | Downloads |",
        "| :--- | :--- | :---: | :---: |",
    ]
    for m in hf_models:
        lines.append(f"| [{m['id']}](https://huggingface.co/{m['id']}) | `{m['pipeline_tag']}` | ❤️ {m['likes']:,} | ⬇️ {m['downloads']:,} |")

    lines += [
        "",
        "## 🧩 Free Public JSON API (Use in Your Apps)",
        "",
        "Fetch the live list directly without any API key:",
        "```bash",
        "curl -s [https://raw.githubusercontent.com/kmanoj30340-dev/free-ai-radar/main/api/free_models.json](https://raw.githubusercontent.com/kmanoj30340-dev/free-ai-radar/main/api/free_models.json)",
        "```",
        "",
        "---",
        "*Automated by GitHub Actions • Runs every 6 hours*",
    ]

    with open("README.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"Done: {up_count}/{len(provider_results)} providers UP, {len(free_models)} free models found.")

if __name__ == "__main__":
    main()
