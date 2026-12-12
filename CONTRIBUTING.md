# Правила работы с репозиторием

## Ветки
- `main` - только проверенная работа, прямые коммиты запрещены (кроме первого).
- Рабочая ветка на каждую методичку: `feature/m<N>-<слово>`, например `feature/m3-docker`.
  Только латиница, цифры и дефис.

## Коммиты
- Сообщение: `М<N>: что сделано`, например `М3: Docker-окружение`.
- Один коммит в `main` на одну методичку (слияние Squash).

## Порядок работы
1. Задача (Issue) на GitHub.
2. `git switch main`, `git pull`, `git switch -c feature/m<N>-<слово>`.
3. Работа, `git add .`, `git commit`, `git push -u origin <ветка>`.
4. Pull Request, в описании `Closes #<номер задачи>`.
5. **Squash and merge**, затем `git switch main`, `git pull`.

## Что не попадает в репозиторий
`.env`, пароли и ключи, `.venv/`, `__pycache__/`. Вместо `.env` хранится `.env.example` без секретов.

## Проверка перед PR
```
pytest -v
python scripts/show_layers.py
```
