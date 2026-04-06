<p align="center">
  <img width="100%" alt="FinCat License Server Banner" src="https://i.imgur.com/9XQdLrG.png">
</p>

<p align="center">
  <img src="https://img.shields.io/github/license/Haillord/FinCat-Licence?style=for-the-badge&color=red" alt="license">
  <img src="https://img.shields.io/github/stars/Haillord/FinCat-Licence?style=for-the-badge&color=red" alt="stars">
  <img src="https://img.shields.io/github/last-commit/Haillord/FinCat-Licence?style=for-the-badge&color=red" alt="last commit">
</p>

<h1 align="center">FinCat License Server</h1>

<p align="center">
  <b>Система лицензирования и управления ключами.</b><br>
  Отдельный сервер для генерации и проверки HWID лицензий.
</p>

---

### ⚡️ Возможности

*   ✅ Генерация лицензий с привязкой к HWID
*   ✅ Активация и деактивация ключей
*   ✅ Веб интерфейс администрирования
*   ✅ REST API для интеграции
*   ✅ Подписывание лицензий AES-256
*   ✅ Встроенный анти дамп и защита
*   ✅ Поддержка офлайн активации
*   ✅ Логирование всех операций

---

### 🛠 Технологический стек

| Компонент | Технологии |
| :--- | :--- |
| **Backend** | Python 3.11 • Flask |
| **База данных** | SQLite3 |
| **Криптография** | AES-256 • RSA |
| **HWID** | Нативный получение идентификаторов железа |
| **Деплой** | Поддержка Heroku, Render, Vercel |

---

### 🚀 Запуск

```bash
# Установить зависимости
pip install -r requirements.txt

# Запустить сервер
python app.py
```

Сервер запустится на порту `:5000`

---

<p align="center">
  <img src="https://img.shields.io/badge/Made%20with-Python-3776AB?style=for-the-badge&logo=python" alt="python">
  <img src="https://img.shields.io/badge/Developer-Haillord-red?style=for-the-badge&logo=telegram" alt="author">
</p>