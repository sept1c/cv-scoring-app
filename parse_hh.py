# parse_hh.py
from __future__ import annotations

import re
from typing import Dict, Any, List

import requests
from bs4 import BeautifulSoup

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0 Safari/537.36"
    )
}


def _clean_text(text: str) -> str:
    text = text.replace("\xa0", " ")
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def fetch_html(url: str, timeout: int = 20) -> str:
    r = requests.get(url, headers=DEFAULT_HEADERS, timeout=timeout)
    r.raise_for_status()
    return r.text


def parse_hh_vacancy(url: str) -> Dict[str, Any]:
    html = fetch_html(url)
    soup = BeautifulSoup(html, "lxml")

    title = ""
    company = ""
    location = ""
    description = ""
    skills: List[str] = []

    h1 = soup.find("h1")
    if h1:
        title = _clean_text(h1.get_text(" ", strip=True))

    company_tag = soup.find(attrs={"data-qa": "vacancy-company-name"})
    if company_tag:
        company = _clean_text(company_tag.get_text(" ", strip=True))

    loc_tag = soup.find(attrs={"data-qa": "vacancy-view-raw-address"})
    if loc_tag:
        location = _clean_text(loc_tag.get_text(" ", strip=True))

    desc_tag = soup.find(attrs={"data-qa": "vacancy-description"})
    if desc_tag:
        description = _clean_text(desc_tag.get_text("\n", strip=True))
    else:
        main = soup.find("main") or soup.body
        if main:
            description = _clean_text(main.get_text("\n", strip=True))[:8000]

    for t in soup.find_all(attrs={"data-qa": "bloko-tag__text"}):
        s = _clean_text(t.get_text(" ", strip=True))
        if s and s.lower() not in {x.lower() for x in skills}:
            skills.append(s)

    return {
        "title": title,
        "company": company,
        "location": location,
        "description": description,
        "skills": skills,
        "source_url": url,
    }


def vacancy_to_text(v: Dict[str, Any]) -> str:
    skills_block = ""
    if v.get("skills"):
        skills_block = "Ключевые навыки:\n" + "\n".join([f"- {s}" for s in v["skills"]])

    text = f"""Источник: {v.get("source_url","")}

Название: {v.get("title","")}
Компания: {v.get("company","")}
Локация: {v.get("location","")}

Описание:
{v.get("description","")}

{skills_block}
"""
    return _clean_text(text)
