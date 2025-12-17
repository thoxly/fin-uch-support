FROM python:3.13.2
RUN apt-get update
WORKDIR /usr/src/app
RUN pip install --upgrade pip
RUN pip install python-dotenv
RUN pip install aiogram==3.22.0