"""
scripts/analyze.py — расчёты по данным из data/raw/.

Читает:
- data/raw/keyrate_*.json (последний файл)
- data/raw/usd_*.xml (все годы)

Пишет в data/processed/:
- monthly.csv — месяц, ставка (конец месяца), средний курс USD за месяц
- rate_changes.csv — месяц, изменение ставки (п.п.)
- correlation.csv — лаг (0..24), корреляция Пирсона между изменением ставки и курсом USD
- anomalies.csv — месяцы, где ставка и курс двигались в одну сторону вопреки ожидаемой реакции

Запуск: python scripts/analyze.py
"""
import json
import re
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent.parent
RAW = BASE / "data" / "raw"
PROC = BASE / "data" / "processed"
PROC.mkdir(parents=True, exist_ok=True)


def load_keyrate():
    files = sorted(RAW.glob("keyrate_*.json"))
    if not files:
        raise FileNotFoundError("Нет data/raw/keyrate_*.json — запустите scripts/fetch.py")
    data = json.loads(files[-1].read_text(encoding="utf-8"))
    df = pd.DataFrame({"date": data["dates"], "rate": data["rates"]})
    df["date"] = pd.to_datetime(df["date"], format="%d.%m.%Y")
    df = df.sort_values("date").drop_duplicates("date", keep="last")
    return df


def load_usd():
    files = sorted(RAW.glob("usd_*.xml"))
    if not files:
        raise FileNotFoundError("Нет data/raw/usd_*.xml — запустите scripts/fetch.py")
    rows = []
    for f in files:
        text = f.read_text(encoding="utf-8")
        for m in re.finditer(r'<Record Date="([^"]+)"[^>]*>.*?<Value>([^<]+)</Value>', text):
            d = pd.to_datetime(m.group(1), format="%d.%m.%Y")
            v = float(m.group(2).replace(",", "."))
            rows.append({"date": d, "usd": v})
    df = pd.DataFrame(rows).sort_values("date").drop_duplicates("date", keep="last")
    return df


def main():
    kr = load_keyrate()
    usd = load_usd()

    # Месячные агрегаты: ставка на конец месяца, средний курс USD за месяц
    kr_m = kr.set_index("date").resample("ME").last().rename(columns={"rate": "rate"})
    usd_m = usd.set_index("date").resample("ME").mean().rename(columns={"usd": "usd_avg"})
    monthly = kr_m.join(usd_m, how="inner").dropna()
    monthly.index.name = "month"
    monthly = monthly.reset_index()
    monthly["month"] = monthly["month"].dt.strftime("%Y-%m")
    monthly.to_csv(PROC / "monthly.csv", index=False)
    print(f"monthly.csv: {len(monthly)} месяцев ({monthly['month'].min()} .. {monthly['month'].max()})")

    # Изменения ставки месяц к месяцу (п.п.)
    monthly["rate_delta"] = monthly["rate"].diff()
    monthly[["month", "rate", "rate_delta"]].to_csv(PROC / "rate_changes.csv", index=False)

    # Кросс-корреляция: изменение ставки ( лаг k ) vs курс USD через k месяцев
    # Для лага k: corr(rate_delta[t], usd_avg[t+k])
    deltas = monthly["rate_delta"].dropna()
    usd_vals = monthly["usd_avg"]
    corr_rows = []
    for k in range(0, 25):
        a = deltas.iloc[: len(deltas) - k] if k else deltas
        b = usd_vals.iloc[k:]
        n = min(len(a), len(b))
        if n < 12:
            continue
        c = a.iloc[:n].corr(b.iloc[:n])
        corr_rows.append({"lag": k, "corr": round(c, 4) if pd.notna(c) else None})
    corr = pd.DataFrame(corr_rows)
    corr.to_csv(PROC / "correlation.csv", index=False)
    if len(corr):
        best = corr.loc[corr["corr"].idxmax()]
        print(f"correlation.csv: макс. корреляция {best['corr']:.4f} при лаге {int(best['lag'])} мес")

    # Аномалии: месяцы, где ставка и курс двигались в одну сторону,
    # хотя ожидаемая реакция ЦБ —反向 (ставка вверх -> курс вниз и наоборот)
    anomalies = monthly.dropna(subset=["rate_delta", "usd_avg"]).copy()
    anomalies["usd_delta"] = anomalies["usd_avg"].diff()
    # Нулевые изменения не участвуют в анализе аномалий
    anomalies = anomalies[(anomalies["rate_delta"] != 0) & (anomalies["usd_delta"] != 0)]
    # Ожидаем: при росте ставки курс падает (укрепление рубля), при снижении — растёт.
    # Аномалия: оба растут или оба падают одновременно (знаки совпадают).
    anomalies["anomaly"] = (
        (anomalies["rate_delta"] > 0) & (anomalies["usd_delta"] > 0)
    ) | ((anomalies["rate_delta"] < 0) & (anomalies["usd_delta"] < 0))
    anom = anomalies[anomalies["anomaly"]][["month", "rate", "rate_delta", "usd_avg", "usd_delta"]]
    anom.to_csv(PROC / "anomalies.csv", index=False)
    print(f"anomalies.csv: {len(anom)} месяцев-аномалий")

    print("Готово.")


if __name__ == "__main__":
    main()