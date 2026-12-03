import os
from openai import OpenAI
from config import GROQ_API_KEY, GROQ_BASE_URL
from prompts import get_prompt


async def generate_telegram_post(vacancy_info: str) -> str:
    """Генерирует пост для Telegram на основе информации о вакансии"""
    
    client = OpenAI(
        api_key=GROQ_API_KEY,
        base_url=GROQ_BASE_URL
    )
    
    # Получаем текущий промпт и подставляем информацию о вакансии
    prompt_template = get_prompt()
    prompt = prompt_template.format(vacancy_info=vacancy_info)
    
    response = client.chat.completions.create(
        # llama-3.3-70b-versatile Groq отключил 16.08.2026. Модель можно сменить
        # переменной окружения GROQ_MODEL, не трогая код.
        model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
        messages=[
            {
                "role": "system", 
                "content": "Ты помощник, который создаёт привлекательные посты для Telegram-канала о работе. Пиши на русском языке."
            },
            {
                "role": "user", 
                "content": prompt
            }
        ],
        # gpt-oss рассуждает перед ответом, и рассуждения тоже тратят токены,
        # поэтому лимит выше, а глубина рассуждений минимальная.
        max_tokens=4000,
        temperature=0.7,
        extra_body={"reasoning_effort": "low"},
    )
    
    return response.choices[0].message.content
