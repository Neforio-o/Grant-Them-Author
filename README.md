# Веб-сервис для поиска песен по неточным или забытым фрагментам текста на английском языке

## Установка и запуск (тестировалось на Fedora Linux)
#### Установка системных зависимостей
```bash
sudo dnf install gcc-c++ python3-devel nodejs
```
#### Настройка виртуального окружения и установка необходимых библиотек
```bash
python -m venv .venv
source .venv/bin/activate
pip install joblib numpy pandas fasttext tqdm scikit-learn flask
```
#### Выполнить обучение модели
Использовали FastText + TF-IDF на корпусе песен, код будет подбирать вес `alpha` и сохранять артефакты в `artifacts/`:
``` bash
cd src
python train.py
```
#### Запуск сайта
Два терминала нужно (один для запуса бекенда, второй для фронта):
Терминал 1:
``` bash
cd src 
python app.py
```
Терминал 2:
```bash 
cd frontend
npm install
npm run dev
```