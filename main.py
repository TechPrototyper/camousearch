from __future__ import annotations

import argparse
import json
import sys

from google_proxy import SearchProxy
from google_proxy.models import SearchRequest


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Google Search Proxy CLI")
    parser.add_argument("query", help="Search query")
    parser.add_argument("--num-results", type=int, default=10, dest="num_results")
    parser.add_argument("--locale", default="en-US")
    parser.add_argument("--country", default="US")
    parser.add_argument("--safe-search", action="store_true", default=False)
    parser.add_argument(
        "--time-range",
        default="any",
        choices=["any", "past_hour", "past_day", "past_week", "past_month", "past_year"],
    )
    parser.add_argument("--headless", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--timeout-seconds", type=int, default=30, dest="timeout_seconds")
    parser.add_argument("--proxy", dest="proxy_server", default=None, help="Proxy server URL (e.g. http://user:pass@host:port)")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    try:
        request = SearchRequest(
            query=args.query,
            num_results=args.num_results,
            locale=args.locale,
            country=args.country,
            safe_search=args.safe_search,
            time_range=args.time_range,
            headless=args.headless,
            timeout_seconds=args.timeout_seconds,
            proxy_server=args.proxy_server,
        )
        response = SearchProxy().search(request)
        print(json.dumps(response.model_dump(mode="json"), ensure_ascii=False))
        return 0 if response.success else 1
    except Exception as exc:
        print(json.dumps({"success": False, "error": str(exc)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
