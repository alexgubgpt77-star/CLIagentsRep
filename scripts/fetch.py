"""
scripts/fetch.py — сбор данных из ЦБ РФ.

Скачивает:
1. Ключевую ставку (https://www.cbr.ru/hd_base/keyrate/) в data/raw/keyrate_YYYY-MM-DD.json
2. Дневные курсы USD (XML_dynamic.asp, VAL_NM_RQ=R01235) по годам в data/raw/usd_YYYY.xml

Запуск: python scripts/fetch.py
"""
import re
import json
import time
from datetime import date
from pathlib import Path

import requests

BASE = Path(__file__).resolve().parent.parent
RAW = BASE / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

TODAY = date.today().isoformat()
HEADERS = {"User-Agent": "Mozilla/5.0 (study project; CLIagents)"}


def fetch_keyrate():
    """Ключевая ставка: страница cbr.ru/hd_base/keyrate/, данные в JSON внутри HTML."""
    url = "https://www.cbr.ru/hd_base/keyrate/"
    r = requests.get(url, headers=HEADERS, timeout=60)
    r.raise_for_status()
    html = r.text
    # Highcharts-конфиг с датами и ставками: "categories":[...],"data":[...]
    m_cat = re.search(r'"categories":\[(.*?)\]', html)
    m_data = re.search(r'"data":\[(.*?)\]', html)
    if not m_cat or not m_data:
        raise RuntimeError("Не найден ряд ключевой ставки на странице ЦБ")
    dates = json.loads("[" + m_cat.group(1) + "]")
    rates = json.loads("[" + m_data.group(1) + "]")
    if len(dates) != len(rates):
        raise RuntimeError(f"Несовпадение длин: {len(dates)} дат vs {len(rates)} ставок")
    out = RAW / f"keyrate_{TODAY}.json"
    out.write_text(json.dumps({"dates": dates, "rates": rates}, ensure_ascii=False), encoding="utf-8")
    print(f"Ключевая ставка: {len(dates)} записей -> {out.name}")
    return out


def fetch_usd_year(year: int):
    """Дневной курс USD за год: XML_dynamic.asp, VAL_NM_RQ=R01235."""
    url = (
        "https://www.cbr.ru/scripts/XML_dynamic.asp"
        f"?date_req1=01/01/{year}&date_req2=31/12/{year}&VAL_NM_RQ=R01235"
    )
    r = requests.get(url, headers=HEADERS, timeout=120)
    r.raise_for_status()
    text = r.content.decode("cp1251")
    records = re.findall(
        r'<Record Date="([^"]+)"[^>]*>.*?<Value>([^<]+)</Value>', text
    )
    if not records:
        raise RuntimeError(f"Пустой ответ ЦБ за {year} год")
    out = RAW / f"usd_{year}.xml"
    out.write_text(text, encoding="utf-8")
    print(f"Курс USD {year}: {len(records)} записей -> {out.name}")
    return out, records


def main():
    fetch_keyrate()
    start_year = 2013
    end_year = date.today().year
    for year in range(start_year, end_year + 1):
        fetch_usd_year(year)
        time.sleep(1)  # пауза между запросами к ЦБ
    print("Готово.")


if __name__ == "__main__":
    main()