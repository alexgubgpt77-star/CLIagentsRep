"""
scripts/build_harness.py — сборка reports/harness.html о связке с агентом.

Читает настройки проекта и собирает отчёт о харнессе.

Запуск: python scripts/build_harness.py
"""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
REPORTS = BASE / "reports"
REPORTS.mkdir(parents=True, exist_ok=True)


def main():
    # Читаем файлы настроек
    agents_md = (BASE / "AGENTS.md").read_text(encoding="utf-8") if (BASE / "AGENTS.md").exists() else ""
    opencode_json = (BASE / "opencode.json").read_text(encoding="utf-8") if (BASE / "opencode.json").exists() else "{}"
    
    agents_dir = BASE / ".opencode" / "agents"
    skills_dir = BASE / ".opencode" / "skills"
    
    # Собираем информацию о субагентах
    subagents = []
    if agents_dir.exists():
        for f in agents_dir.glob("*.md"):
            subagents.append({
                "name": f.stem,
                "file": str(f.relative_to(BASE)),
                "description": "См. файл"
            })
    
    # Собираем информацию о скиллах
    skills = []
    if skills_dir.exists():
        for skill_dir in skills_dir.iterdir():
            if skill_dir.is_dir():
                skill_md = skill_dir / "SKILL.md"
                skills.append({
                    "name": skill_dir.name,
                    "file": str(skill_md.relative_to(BASE)) if skill_md.exists() else str(skill_dir.relative_to(BASE)),
                    "description": "См. SKILL.md"
                })
    
    # HTML
    html = f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<title>Harness: Ключевая ставка и курс USD</title>
<style>
body {{ font-family: system-ui, sans-serif; max-width: 900px; margin: 0 auto; padding: 2rem; line-height: 1.6; }}
h1 {{ border-bottom: 2px solid #333; padding-bottom: 0.5rem; }}
h2 {{ margin-top: 2rem; }}
table {{ border-collapse: collapse; width: 100%; margin: 1rem 0; }}
th, td {{ border: 1px solid #ddd; padding: 0.5rem; text-align: left; }}
th {{ background: #f0f0f0; }}
.schema {{ background: #f5f5f5; padding: 1rem; border-radius: 8px; margin: 1rem 0; font-family: monospace; }}
.note {{ background: #e8f4f8; padding: 1rem; border-radius: 8px; margin: 1rem 0; }}
</style>
</head>
<body>
<h1>Harness проекта: Ключевая ставка и курс USD</h1>

<h2>Схема связки</h2>
<div class="schema">
я (пользователь) → opencode (модель) → AGENTS.md → субагенты, скиллы → scripts/ → data/ → reports/
</div>

<h2>Элементы харнесса</h2>
<table>
<tr><th>Элемент</th><th>Тип</th><th>Где настроен</th><th>Что делает</th><th>Зачем в проекте</th></tr>
<tr>
<td>plan-reviewer</td>
<td>субагент</td>
<td>.opencode/agents/plan-reviewer.md</td>
<td>Проверяет план и источник, ничего не правит</td>
<td>Gate перед сбором данных: реальная проверка источника тестовым запросом</td>
</tr>
<tr>
<td>html-report</td>
<td>скил</td>
<td>.opencode/skills/html-report/</td>
<td>Собирает отчёт по шаблону</td>
<td>Единый вид report.html при каждой пересборке</td>
</tr>
</table>

<h2>Что намеренно НЕ подключено</h2>
<div class="note">
<ul>
<li><strong>MCP-серверы:</strong> не использовались в этом проекте — данные собирались напрямую из ЦБ РФ через requests.</li>
<li><strong>Внешние API:</strong> не подключались — все данные из открытых источников ЦБ РФ.</li>
</ul>
</div>

<h2>Правила проекта (AGENTS.md)</h2>
<div class="note">
{agents_md[:500]}...
</div>

<h2>Воспроизводимость</h2>
<p>Отчёт пересобирается одной командой:</p>
<pre><code>python scripts/fetch.py
python scripts/analyze.py
python scripts/build_report.py</code></pre>

<p>Код лежит в scripts/, данные — в data/raw/ и data/processed/, отчёты — в reports/.</p>

</body>
</html>
"""
    
    out = REPORTS / "harness.html"
    out.write_text(html, encoding="utf-8")
    print(f"Harness-отчёт собран: {out}")


if __name__ == "__main__":
    main()