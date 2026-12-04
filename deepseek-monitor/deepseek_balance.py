#!/usr/bin/env python3
# DeepSeek API Balance Checker - with local usage tracking

import os
import json
import time
import requests
from pathlib import Path
from datetime import datetime, timedelta

CONFIG_FILE = Path(__file__).parent / "config.json"
HISTORY_FILE = Path(__file__).parent / "usage_history.json"
DEEPSEEK_API_BASE = "https://api.deepseek.com"

# Approximate token pricing (CNY per 1M tokens)
PRICING = {
    "deepseek-chat": {"input": 1.0, "output": 2.0},
    "deepseek-reasoner": {"input": 4.0, "output": 16.0},
}
AVG_PRICE_PER_1M = 2.0  # blended estimate


def load_config():
    api_key = os.environ.get("DEEPSEEK_API_KEY", "")
    config = {"api_key": api_key, "update_interval": 120}
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                config.update(json.load(f))
        except Exception:
            pass
    return config


def save_config(config):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)


def load_history():
    if HISTORY_FILE.exists():
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"records": []}


def save_history(history):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2, ensure_ascii=False)


def get_balance(api_key):
    headers = {"Authorization": f"Bearer {api_key}"}
    try:
        resp = requests.get(f"{DEEPSEEK_API_BASE}/user/balance", headers=headers, timeout=15)
        if resp.status_code == 200:
            return resp.json()
        return {"error": f"HTTP {resp.status_code}", "detail": resp.text[:200]}
    except requests.exceptions.Timeout:
        return {"error": "timeout", "detail": "request timed out"}
    except requests.exceptions.ConnectionError:
        return {"error": "connection", "detail": "could not reach api.deepseek.com"}
    except Exception as e:
        return {"error": "exception", "detail": str(e)}


def record_balance(balance_data):
    """Save balance snapshot to local history."""
    history = load_history()
    now = datetime.now().isoformat()

    total_balance = 0.0
    if "balance_infos" in balance_data:
        for info in balance_data["balance_infos"]:
            total_balance += float(info.get("total_balance", 0))

    history["records"].append({
        "time": now,
        "total_balance": total_balance,
    })

    # Keep only last 90 days
    cutoff = (datetime.now() - timedelta(days=90)).isoformat()
    history["records"] = [r for r in history["records"] if r["time"] >= cutoff]

    save_history(history)
    return history


def calculate_usage(history):
    """Calculate monthly spending and estimated tokens from balance history."""
    records = history.get("records", [])
    if len(records) < 2:
        return {"monthly_spend": 0.0, "estimated_tokens": 0, "today_spend": 0.0}

    now = datetime.now()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    # Find balance at month start (closest record)
    month_records = [r for r in records if r["time"] < month_start.isoformat()]
    if not month_records and records:
        month_records = [records[0]]  # fallback to earliest

    # Current balance
    current_balance = records[-1]["total_balance"]

    if month_records:
        month_start_balance = month_records[-1]["total_balance"]
        monthly_spend = max(0, month_start_balance - current_balance)
    else:
        monthly_spend = 0.0

    # Today spend
    today_records = [r for r in records if r["time"] >= today_start.isoformat()]
    if len(today_records) >= 2:
        today_spend = max(0, today_records[0]["total_balance"] - current_balance)
    else:
        today_spend = 0.0

    # Estimate tokens (blended rate)
    estimated_tokens = int(monthly_spend / AVG_PRICE_PER_1M * 1_000_000) if AVG_PRICE_PER_1M > 0 else 0

    return {
        "monthly_spend": round(monthly_spend, 4),
        "today_spend": round(today_spend, 4),
        "estimated_tokens": estimated_tokens,
    }


def get_full_status(api_key):
    data = get_balance(api_key)
    if "error" in data:
        return {"error": data["error"], "detail": data.get("detail")}

    history = record_balance(data)
    usage = calculate_usage(history)

    infos = data.get("balance_infos", [])
    result = {
        "status": "ok",
        "accounts": [],
        "usage": usage,
    }

    for info in infos:
        total = float(info.get("total_balance", 0))
        used = float(info.get("topped_up_balance", 0))
        granted = float(info.get("granted_balance", 0))
        result["accounts"].append({
            "currency": info.get("currency", "???"),
            "total": total,
            "used": used,
            "granted": granted,
            "remaining": total - used,
        })

    return result


def format_balance(data):
    if "error" in data:
        return f"[Err] {data['error']}: {data.get('detail','')}"

    infos = data.get("balance_infos", [])
    lines = []
    for info in infos:
        c = info.get("currency", "???")
        t = float(info.get("total_balance", 0))
        u = float(info.get("topped_up_balance", 0))
        g = float(info.get("granted_balance", 0))
        lines.append(f"[{c}] Total: {t} | Used: {u} | Grant: {g} | Rem: {t-u}")
    return "\n".join(lines)


if __name__ == "__main__":
    config = load_config()
    api_key = config.get("api_key", "")
    if not api_key:
        print("[Config] Set DEEPSEEK_API_KEY env var or edit config.json")
    else:
        print("Querying DeepSeek...")
        status = get_full_status(api_key)
        print(json.dumps(status, indent=2, ensure_ascii=False))
