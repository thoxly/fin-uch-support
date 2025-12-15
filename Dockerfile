FROM python:3.13.2

# Обновление системных пакетов
RUN apt-get update && apt-get clean

# Рабочая директория
WORKDIR /usr/src/app

# Копируем requirements.txt и устанавливаем зависимости
COPY app/requirements.txt .
RUN pip install --upgrade pip
RUN pip install -r requirements.txt
RUN pip install python-dotenv

# Копируем весь код приложения
COPY app/ .

# Команда запуска
CMD ["python", "main.py"]