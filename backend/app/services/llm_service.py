import json
import re
import requests
from app.core.config import OPENROUTER_API_KEY
from app.utils.logger import get_logger

logger = get_logger()
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

# Theo yêu cầu, sử dụng ID openrouter/free để OpenRouter tự route đến free model tốt nhất
MODEL = "openrouter/free"

def _call_openrouter(prompt: str, system_prompt: str = "") -> str:
    if not OPENROUTER_API_KEY:
        logger.error("OPENROUTER_API_KEY is not set!")
        return "{}"

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "http://localhost:8000",
        "X-Title": "Vinmec Healthcare Assistant",
    }
    
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    payload = {
        "model": MODEL,
        "messages": messages,
        "temperature": 0.1
    }

    try:
        response = requests.post(OPENROUTER_URL, headers=headers, json=payload, timeout=60)
        response.raise_for_status()
        data = response.json()
        return data['choices'][0]['message']['content']
    except Exception as e:
        logger.error(f"OpenRouter API error: {e}")
        return "{}"

def call_llm(prompt: str, system_prompt: str = "") -> str:
    return _call_openrouter(prompt, system_prompt)

def call_llm_structured(prompt: str, schema_class, system_prompt: str = "") -> str:
    # Lấy Schema docs
    schema_docs = json.dumps(schema_class.model_json_schema(), ensure_ascii=False)
    
    # Ép LLM free trả về JSON hợp lệ theo Schema
    sys_prompt = system_prompt + f"\n\n[RẤT QUAN TRỌNG] Trả về ĐÚNG MỘT DỮ LIỆU ĐỊNH DẠNG JSON, KHÔNG CÓ BẤT KỲ CÂU TỪ HAY GIẢI THÍCH NÀO THÊM, tuân thủ Schema sau:\n{schema_docs}"
    
    raw_response = _call_openrouter(prompt, sys_prompt)
    
    # Làm sạch raw_response (bỏ các formatting markdown của free LLM)
    # Ví dụ: ```json { ... } ```
    if "```json" in raw_response:
        raw_response = raw_response.split("```json")[1].split("```")[0]
    elif "```" in raw_response:
        raw_response = raw_response.split("```")[1].split("```")[0]
        
    return raw_response.strip()
