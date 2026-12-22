# -*- coding: utf-8 -*-
"""
豆瓣电影信息爬虫（优化版）

功能：
    1. 抓取「最新 / 热门 / 豆瓣高分 / 冷门佳片」电影（走豆瓣 JSON 接口，快且稳定）
    2. 抓取豆瓣电影 Top250（解析 HTML 页面，保留原脚本能力）
    3. 结果打印成对齐表格，并可保存为 CSV（Excel 可直接打开）和 JSON

用法：
    python 爬虫电影.py                     # 默认：最新 20 部
    python 爬虫电影.py -m hot -n 40        # 热门 40 部
    python 爬虫电影.py -m top250 -n 250    # Top250
    python 爬虫电影.py -m high -n 30       # 豆瓣高分 30 部
    python 爬虫电影.py -m latest --no-save # 只看不存

依赖：
    pip install requests beautifulsoup4
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
import time
import unicodedata
from datetime import datetime
from pathlib import Path

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# ---------------------------------------------------------------- 配置区

SUBJECTS_API = "https://movie.douban.com/j/search_subjects"
TOP250_URL = "https://movie.douban.com/top250"

# 接口支持的标签（中文直接传，requests 会自动 URL 编码）
TAGS = {
    "latest": "最新",
    "hot": "热门",
    "high": "豆瓣高分",
    "niche": "冷门佳片",
}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/javascript, */*; q=0.01",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Referer": "https://movie.douban.com/",
    "X-Requested-With": "XMLHttpRequest",
}

PAGE_SIZE = 20          # 接口单页最多 20 条
TIMEOUT = 15            # 单次请求超时（秒）
DELAY = 1.0             # 翻页基础间隔（秒），可用 --delay 覆盖
OUTPUT_DIR = Path(__file__).resolve().parent


# ---------------------------------------------------------------- 基础工具

def build_session() -> requests.Session:
    """带自动重试的会话：遇到 429/5xx 自动退避重试，失败率高时更稳。"""
    session = requests.Session()
    session.headers.update(HEADERS)
    retry = Retry(
        total=3,
        backoff_factor=1.5,                  # 1.5s, 3s, 6s
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset(["GET"]),
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry, pool_maxsize=10)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


def polite_sleep() -> None:
    """请求之间随机间隔，降低被封 IP 的概率。"""
    time.sleep(max(DELAY, 0) + random.uniform(0.2, 0.6))


def display_width(text: str) -> int:
    """中文字符按 2 列计算，保证表格对齐。"""
    return sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in text)


def pad(text: str, width: int) -> str:
    return text + " " * max(0, width - display_width(text))


def parse_rate(value) -> float:
    """把评分字符串转成 float，缺失返回 0.0。"""
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return 0.0


# ---------------------------------------------------------------- 数据抓取

def fetch_subjects(tag: str, limit: int, session: requests.Session) -> list[dict]:
    """分页抓取豆瓣「最新 / 热门 / 高分」列表。"""
    movies: list[dict] = []
    seen: set[str] = set()
    start = 0

    if limit <= 0:
        return movies

    while len(movies) < limit:
        params = {
            "type": "movie",
            "tag": tag,
            "sort": "recommend",
            "page_limit": PAGE_SIZE,
            "page_start": start,
        }
        try:
            resp = session.get(SUBJECTS_API, params=params, timeout=TIMEOUT)
            resp.raise_for_status()
            subjects = resp.json().get("subjects", [])
        except requests.RequestException as exc:
            print(f"[警告] 第 {start // PAGE_SIZE + 1} 页请求失败：{exc}")
            break
        except ValueError:
            print("[警告] 接口返回的不是合法 JSON，可能触发了反爬，稍后再试。")
            break

        if not subjects:
            break

        new_count = 0
        for item in subjects:
            subject_id = item.get("id")
            if not subject_id or subject_id in seen:
                continue
            seen.add(subject_id)
            movies.append(
                {
                    "title": item.get("title", "").strip(),
                    "rating": parse_rate(item.get("rate")),
                    "url": item.get("url", ""),
                    "is_new": bool(item.get("is_new")),
                    "playable": bool(item.get("playable")),
                }
            )
            new_count += 1

        # 翻页没有新数据说明到底了，避免死循环
        if new_count == 0:
            break

        start += PAGE_SIZE
        if len(movies) < limit:
            polite_sleep()

    return movies[:limit]


def _parse_top250_page(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    page_movies = []

    for item in soup.select("div.item"):
        # 中文名 + 原名会分别放在 .title 里，第一个是中文名
        titles = [t.get_text(strip=True) for t in item.select(".hd .title")]
        title = titles[0] if titles else "未知"
        other_title = titles[1].lstrip("/ ").strip() if len(titles) > 1 else ""

        rating_tag = item.select_one(".rating_num")
        rating = parse_rate(rating_tag.get_text(strip=True) if rating_tag else "")

        quote_tag = item.select_one(".quote .inq")
        quote = quote_tag.get_text(strip=True) if quote_tag else ""

        rank_tag = item.select_one(".pic em")
        rank = rank_tag.get_text(strip=True) if rank_tag else ""

        link_tag = item.select_one(".hd a")
        url = link_tag.get("href", "") if link_tag else ""

        page_movies.append(
            {
                "rank": int(rank) if rank.isdigit() else 0,
                "title": title,
                "other_title": other_title,
                "rating": rating,
                "quote": quote,
                "url": url,
            }
        )
    return page_movies


def fetch_top250(session: requests.Session, limit: int = 250) -> list[dict]:
    """抓取 Top250，一页 25 条。"""
    movies: list[dict] = []
    for start in range(0, min(limit, 250), 25):
        params = {"start": start, "filter": ""}
        try:
            resp = session.get(TOP250_URL, params=params, timeout=TIMEOUT)
            resp.raise_for_status()
        except requests.RequestException as exc:
            print(f"[警告] Top250 第 {start // 25 + 1} 页请求失败：{exc}")
            break

        movies.extend(_parse_top250_page(resp.text))
        if start + 25 < min(limit, 250):
            polite_sleep()

    return movies[:limit]


# ---------------------------------------------------------------- 展示与保存

def print_table(movies: list[dict]) -> None:
    """打印对齐表格。"""
    if not movies:
        print("没有获取到数据。")
        return

    has_rank = any("rank" in m for m in movies)
    header = ["序号"]
    widths = [6]
    if has_rank:
        header.append("排名")
        widths.append(6)
    header += ["电影名称", "评分"]
    widths += [38, 6]

    title_width = max([display_width(m.get("title", "")) for m in movies] + [10])
    title_width = min(max(title_width, 20), 38)
    widths[-2] = title_width

    line = "  ".join(pad(h, w) for h, w in zip(header, widths))
    print(line)
    print("-" * display_width(line))

    for index, movie in enumerate(movies, 1):
        title = movie.get("title", "")
        if display_width(title) > title_width:
            # 超长标题截断，避免表格错位
            cut, width = "", 0
            for ch in title:
                step = 2 if unicodedata.east_asian_width(ch) in "WF" else 1
                if width + step > title_width - 1:
                    break
                cut += ch
                width += step
            title = cut + "…"

        cells = [str(index)]
        if has_rank:
            cells.append(str(movie.get("rank", "")))
        cells += [title, f"{movie.get('rating', 0):.1f}"]
        print("  ".join(pad(c, w) for c, w in zip(cells, widths)))


def save_csv(movies: list[dict], path: Path) -> None:
    """utf-8-sig 编码，Excel 打开不乱码。"""
    fields: list[str] = []
    for movie in movies:
        for key in movie:
            if key not in fields:
                fields.append(key)

    with path.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(movies)


def save_json(movies: list[dict], path: Path) -> None:
    with path.open("w", encoding="utf-8") as fh:
        json.dump(movies, fh, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------- 入口

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="豆瓣电影信息爬虫（最新 / 热门 / 高分 / Top250）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "示例：\n"
            "  python 爬虫电影.py -m latest -n 20\n"
            "  python 爬虫电影.py -m top250 -n 50\n"
            "  python 爬虫电影.py -m high --no-save"
        ),
    )
    parser.add_argument(
        "-m", "--mode",
        default="latest",
        choices=["latest", "hot", "high", "niche", "top250"],
        help="抓取类型：latest=最新(默认) hot=热门 high=豆瓣高分 niche=冷门佳片 top250=TOP250",
    )
    parser.add_argument("-n", "--limit", type=int, default=20, help="抓取数量，默认 20")
    parser.add_argument("-o", "--output", default=str(OUTPUT_DIR), help="保存目录，默认脚本所在目录")
    parser.add_argument("--no-save", action="store_true", help="只打印，不保存文件")
    parser.add_argument("--delay", type=float, default=1.0, help="翻页间隔秒数，默认 1.0")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.limit <= 0:
        print("抓取数量必须大于 0。")
        return 1

    global DELAY
    DELAY = args.delay

    session = build_session()
    started = datetime.now()

    print(f"开始抓取：{args.mode}，目标 {args.limit} 条 …")
    try:
        if args.mode == "top250":
            movies = fetch_top250(session, args.limit)
        else:
            movies = fetch_subjects(TAGS[args.mode], args.limit, session)
    except KeyboardInterrupt:
        print("\n已取消。")
        return 130
    finally:
        session.close()

    if not movies:
        print("抓取失败或结果为空，请检查网络 / 代理后重试。")
        return 1

    print(f"共获取 {len(movies)} 部电影，用时 {(datetime.now() - started).seconds}s\n")
    print_table(movies)

    if not args.no_save:
        out_dir = Path(args.output)
        out_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        # top250 用 rank 排序，其余按接口返回顺序
        csv_path = out_dir / f"电影_{args.mode}_{stamp}.csv"
        json_path = out_dir / f"电影_{args.mode}_{stamp}.json"
        save_csv(movies, csv_path)
        save_json(movies, json_path)
        print(f"\n已保存：\n  {csv_path}\n  {json_path}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
