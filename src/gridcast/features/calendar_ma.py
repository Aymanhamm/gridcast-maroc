"""Moroccan public holidays and Ramadan periods, hard-coded for the years covered by the data.

Years covered: 2017 (Tetouan), 2022, 2023, 2024 (Laayoune, Boujdour, Foum El Oued, Marrakech).

Fixed-date (civil) holidays, every year:
  01-01 New Year | 01-11 Proclamation of Independence Manifesto | 05-01 Labour Day
  07-30 Throne Day | 08-14 Oued Ed-Dahab Allegiance | 08-20 Revolution of the King and the People
  08-21 Youth Day | 11-06 Green March | 11-18 Independence Day
  01-14 Amazigh New Year (Yennayer) — public holiday from 2024 only (royal decision of May 2023).

Religious holidays follow the Hijri calendar and the official moon sighting announced by
the Moroccan Ministry of Habous and Islamic Affairs; Morocco is often one day after the
Middle East. Dates below are the days observed in Morocco (two days for each Eid).
Islamic New Year and Mawlid dates may be off by one day depending on the sources;
this has a negligible effect on an hourly model.

Ramadan periods = first day of fasting -> last day before Eid al-Fitr (inclusive).
Sources: official Habous announcements as reported by the Moroccan press (MAP),
cross-checked with timeanddate.com "Holidays in Morocco" for each year.
"""

from __future__ import annotations

from datetime import date

import pandas as pd

FIXED_HOLIDAYS = ["01-01", "01-11", "05-01", "07-30", "08-14", "08-20", "08-21", "11-06", "11-18"]
YENNAYER_FROM_YEAR = 2024
YENNAYER = "01-14"

RELIGIOUS_HOLIDAYS: dict[int, dict[str, list[str]]] = {
    2017: {
        "eid_al_fitr": ["2017-06-26", "2017-06-27"],
        "eid_al_adha": ["2017-09-01", "2017-09-02"],
        "islamic_new_year": ["2017-09-22"],
        "mawlid": ["2017-12-01", "2017-12-02"],
    },
    2022: {
        "eid_al_fitr": ["2022-05-03", "2022-05-04"],
        "eid_al_adha": ["2022-07-10", "2022-07-11"],
        "islamic_new_year": ["2022-07-30"],
        "mawlid": ["2022-10-09", "2022-10-10"],
    },
    2023: {
        "eid_al_fitr": ["2023-04-22", "2023-04-23"],
        "eid_al_adha": ["2023-06-29", "2023-06-30"],
        "islamic_new_year": ["2023-07-19"],
        "mawlid": ["2023-09-28", "2023-09-29"],
    },
    2024: {
        "eid_al_fitr": ["2024-04-10", "2024-04-11"],
        "eid_al_adha": ["2024-06-17", "2024-06-18"],
        "islamic_new_year": ["2024-07-08"],
        "mawlid": ["2024-09-16", "2024-09-17"],
    },
}

RAMADAN: dict[int, tuple[str, str]] = {
    2017: ("2017-05-28", "2017-06-25"),
    2022: ("2022-04-03", "2022-05-02"),
    2023: ("2023-03-23", "2023-04-21"),
    2024: ("2024-03-12", "2024-04-09"),
}

COVERED_YEARS = sorted(RAMADAN)


def holidays(years: list[int] | None = None) -> set[date]:
    """All Moroccan public holidays for the given years (default: all covered years)."""
    out: set[date] = set()
    for y in years or COVERED_YEARS:
        for md in FIXED_HOLIDAYS:
            out.add(date.fromisoformat(f"{y}-{md}"))
        if y >= YENNAYER_FROM_YEAR:
            out.add(date.fromisoformat(f"{y}-{YENNAYER}"))
        for days in RELIGIOUS_HOLIDAYS.get(y, {}).values():
            out.update(date.fromisoformat(d) for d in days)
    return out


def is_holiday(ts: pd.DatetimeIndex) -> pd.Series:
    hol = holidays(sorted(set(ts.year)))
    return pd.Series([d in hol for d in ts.date], index=ts, dtype="int8")


def is_ramadan(ts: pd.DatetimeIndex) -> pd.Series:
    flag = pd.Series(0, index=ts, dtype="int8")
    days = ts.normalize()
    for start, end in RAMADAN.values():
        flag[(days >= pd.Timestamp(start)) & (days <= pd.Timestamp(end))] = 1
    return flag


def check_coverage(ts: pd.DatetimeIndex) -> list[int]:
    """Years present in `ts` for which no calendar is coded (to warn the user)."""
    return sorted(set(ts.year) - set(COVERED_YEARS))
