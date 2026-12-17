"""
scripts/build_report.py — сборка reports/report.html из data/processed/.

Читает:
- data/processed/monthly.csv
- data/processed/correlation.csv
- data/processed/anomalies.csv

Пишет: reports/report.html

Запуск: python scripts/build_report.py
"""
import json
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent.parent
PROC = BASE / "data" / "processed"
REPORTS = BASE / "reports"
REPORTS.mkdir(parents=True, exist_ok=True)


def main():
    monthly = pd.read_csv(PROC / "monthly.csv")
    corr = pd.read_csv(PROC / "correlation.csv")
    anom = pd.read_csv(PROC / "anomalies.csv")

    # Краткий вывод
    best = corr.loc[corr["corr"].idxmax()]
    summary = f"""
    За период {monthly['month'].min()} — {monthly['month'].max()} ({len(monthly)} месяцев) 
    ключевая ставка ЦБ РФ менялась от {monthly['rate'].min():.1f}% до {monthly['rate'].max():.1f}%, 
    курс USD — от {monthly['usd_avg'].min():.1f} до {monthly['usd_avg'].max():.1f} ₽.
    
    Максимальная корреляция между изменением ставки и курсом USD: 
    <strong>{best['corr']:.4f} при лаге {int(best['lag'])} месяцев</strong>.
    
    Выявлено <strong>{len(anom)} месяцев-аномалий</strong>, где ставка и курс двигались 
    в одну сторону вопреки ожидаемой реакции.
    """

    # Таблицы
    tables_html = """
    <h3>Изменения ключевой ставки (первые 20 месяцев)</h3>
    """ + monthly.head(20)[["month", "rate"]].to_html(index=False, classes="table") + """
    
    <h3>Месяцы-аномалии</h3>
    """ + anom.to_html(index=False, classes="table")

    # Метод
    method = """
    <p><strong>Источник данных:</strong></p>
    <ul>
      <li>Ключевая ставка: <a href="https://www.cbr.ru/hd_base/keyrate/">Банк России, cbr.ru</a> 
      (выгрузка 17.12.2026, 3324 записи с 17.09.2013)</li>
      <li>Курс USD: <a href="https://www.cbr.ru/scripts/XML_dynamic.asp">Банк России, XML-сервис 
      динамических курсов</a> (VAL_NM_RQ=R01235, дневные курсы 2013–2026)</li>
    </ul>
    <p><strong>Метод:</strong></p>
    <ol>
      <li>Сбор сырых данных: scripts/fetch.py</li>
      <li>Агрегация по месяцам: ставка на конец месяца, средний курс USD за месяц</li>
      <li>Кросс-корреляция: corr(rate_delta[t], usd_avg[t+k]) для лагов k=0..24</li>
      <li>Аномалии: месяцы, где ставка и курс двигались в одну сторону</li>
    </ol>
    <p><strong>Код:</strong> scripts/fetch.py, scripts/analyze.py, scripts/build_report.py</p>
    """

    # Ограничения
    limits = """
    <ul>
      <li>Ключевая ставка — решения СД ЦБ, не всегда совпадают по дате с месяцем наблюдения курса; лаг может смещаться.</li>
      <li>Курс USD — официальный курс ЦБ на каждый день; для месячного анализа используется средний курс за месяц.</li>
      <li>Correlation не означает причинность: это описание совпадения во времени, а не доказательство влияния.</li>
    </ul>
    """

    # Скрипт для графиков
    charts_script = f"""
    // График 1: ставка и курс USD по месяцам
    var months = {json.dumps(monthly['month'].tolist())};
    var rates = {json.dumps(monthly['rate'].tolist())};
    var usd = {json.dumps(monthly['usd_avg'].round(2).tolist())};
    
    Plotly.newPlot('chart1', [
      {{x: months, y: rates, name: 'Ключевая ставка, %', yaxis: 'y1'}},
      {{x: months, y: usd, name: 'Курс USD, ₽', yaxis: 'y2'}}
    ], {{
      title: 'Ключевая ставка и курс USD по месяцам',
      xaxis: {{title: 'Месяц'}},
      yaxis: {{title: 'Ставка, %', side: 'left'}},
      yaxis2: {{title: 'Курс USD, ₽', side: 'right', overlaying: 'y'}},
      legend: {{x: 0.5, y: 1.15, orientation: 'h'}}
    }});
    
    // График 2: кросс-корреляция по лагам
    var lags = {json.dumps(corr['lag'].tolist())};
    var corrs = {json.dumps(corr['corr'].tolist())};
    
    Plotly.newPlot('chart2', [
      {{x: lags, y: corrs, mode: 'lines+markers', name: 'Корреляция'}}
    ], {{
      title: 'Кросс-корреляция: изменение ставки vs курс USD (лаг 0-24 мес)',
      xaxis: {{title: 'Лаг, месяцев'}},
      yaxis: {{title: 'Корреляция Пирсона'}}
    }});
    """

    # Читаем шаблон и подставляем
    template = (BASE / ".opencode" / "skills" / "html-report" / "template.html").read_text(encoding="utf-8")
    html = template.replace("{{TITLE}}", "Ключевая ставка и курс USD")
    html = html.replace("{{SUMMARY}}", summary)
    html = html.replace("{{TABLES}}", tables_html)
    html = html.replace("{{METHOD}}", method)
    html = html.replace("{{LIMITS}}", limits)
    html = html.replace("{{CHARTS_SCRIPT}}", charts_script)

    out = REPORTS / "report.html"
    out.write_text(html, encoding="utf-8")
    print(f"Отчёт собран: {out}")


if __name__ == "__main__":
    main()