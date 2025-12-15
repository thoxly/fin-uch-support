# utils/parsing.py
"""
Модуль парсинга параметров команды /start
Поддерживает формат: /start cid=...&cname=... (URLSearchParams от клиента)
"""
from urllib.parse import parse_qs, unquote


def parse_start_args(start_args: str) -> dict[str, str]:
    """
    Парсинг аргументов команды /start
    
    Поддерживаемые форматы:
    
    1. URL параметры (от веб-клиента):
       cid=d013f2a57f8b445b&cname=%D0%9E%D0%9E%D0%9E+%D0%A0%D0%BE%D0%BC%D0%B0%D1%88%D0%BA%D0%B0
       
    2. Старый формат (совместимость):
       user123_company456_CompanyName
    
    Параметры:
    - cid (company_id) - ID компании
    - cname (company_name) - Название компании (может быть кириллица, URL-encoded)
    - uid (user_id) - ID пользователя во внешней системе
    
    Возвращает словарь:
    {
        'external_user_id': '123',
        'company_id': 'd013f2a57f8b445b',
        'company_name': 'ООО Ромашка'
    }
    """
    result = {
        'external_user_id': None,
        'company_id': None,
        'company_name': None
    }
    
    if not start_args:
        return result
    
    try:
        # Формат 1: URL параметры (cid=...&cname=...)
        if '=' in start_args and ('cid=' in start_args or 'cname=' in start_args or 'uid=' in start_args):
            # Парсим как query string
            params = parse_qs(start_args)
            
            # Извлекаем параметры (parse_qs возвращает списки)
            if 'cid' in params:
                company_id = params['cid'][0]
                result['company_id'] = unquote(company_id).strip()
            
            if 'cname' in params:
                company_name = params['cname'][0]
                # Декодируем URL-encoded строку (включая кириллицу)
                result['company_name'] = unquote(company_name).strip()
            
            if 'uid' in params:
                user_id = params['uid'][0]
                result['external_user_id'] = unquote(user_id).strip()
        
        # Формат 2: Старый формат для обратной совместимости (user123_company456_Name)
        elif '_' in start_args and not '=' in start_args:
            parts = start_args.split('_')
            
            if len(parts) >= 2:
                user_part = parts[0]
                company_part = parts[1]
                company_name = '_'.join(parts[2:]) if len(parts) > 2 else ""
                
                # Извлекаем ID (убираем префиксы если есть)
                result['external_user_id'] = user_part.replace('user', '') if 'user' in user_part else user_part
                result['company_id'] = company_part.replace('company', '') if 'company' in company_part else company_part
                result['company_name'] = company_name
        
        # Формат 3: Простая строка (только company_id или что-то еще)
        else:
            # Пытаемся интерпретировать как company_id
            result['company_id'] = start_args.strip()
    
    except Exception as e:
        # Если парсинг не удался, логируем но не падаем
        print(f"[PARSING] Ошибка парсинга start_args: {e}")
        print(f"[PARSING] start_args = {start_args}")
    
    return result

