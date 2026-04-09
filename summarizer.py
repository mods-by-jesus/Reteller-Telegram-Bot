import os
from google import genai
from google.genai import types

def generate_summary(messages_list) -> str:
    # messages_list is a list of tuples (username, text)
    if not messages_list:
        return "Нет сообщений для пересказа."
        
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return "Ошибка: не задан GEMINI_API_KEY. Проверьте ваш файл .env"
        
    client = genai.Client(api_key=api_key)
    
    # Формируем текст лога чата
    chat_log = ""
    for username, text in messages_list:
        display_name = username if username else "Неизвестный"
        chat_log += f"{display_name}: {text}\n"
    
    prompt = f"""Ниже приведен лог переписки в чате. 
Составь краткий и информативный пересказ, выдели главные темы обсуждения и кто что предлагал или говорил.
Сделай это в удобном для чтения формате, можешь использовать списки и эмодзи.

Лог переписки:
{chat_log}
"""
    
    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.3,
            )
        )
        return response.text
    except Exception as e:
        return f"Произошла ошибка при генерации пересказов: {e}"
