import datetime

MAX_MESSAGES_PER_CHAT = 500

# Глобальный словарь для хранения сообщений в памяти.
# Ключ: chat_id (int), Значение: список словарей с сообщениями
_storage = {}

def init_db():
    # Для in-memory ничего инициализировать не нужно, но оставим функцию 
    # для совместимости
    pass

def save_message(chat_id: int, message_id: int, user_id: int, username: str, text: str):
    if chat_id not in _storage:
        _storage[chat_id] = []
        
    now = datetime.datetime.now()
    
    # Добавляем новое сообщение
    _storage[chat_id].append({
        "username": username,
        "text": text,
        "timestamp": now
    })
    
    # Если превысили лимит, удаляем самые старые
    if len(_storage[chat_id]) > MAX_MESSAGES_PER_CHAT:
        _storage[chat_id] = _storage[chat_id][-MAX_MESSAGES_PER_CHAT:]

def get_last_messages(chat_id: int, limit: int = 50):
    if chat_id not in _storage:
        return []
    
    # Берем последние `limit` сообщений
    messages = _storage[chat_id][-limit:]
    
    # Возвращаем в формате списка кортежей, как ожидает summarizer
    return [(msg["username"], msg["text"]) for msg in messages]
