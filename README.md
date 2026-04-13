# Google Search Proxy

[![CI](https://github.com/timw/mcp-google/actions/workflows/test.yml/badge.svg)](https://github.com/timw/mcp-google/actions/workflows/test.yml)
[![Python](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Google Search Proxy is a Python service/CLI that runs humanized Google queries through Camoufox + Playwright and returns structured JSON (organic results, optional AI overview, metadata, and error model). 

IMPORTANT - PLEASE READ THIS:

This small piece of AI-generated software is for low volume testing and experimentation only. Integrating this into application software will break compliance with Google regulations resulting in a violation of usage terms of Google's search engine. Any other use than casual, low volume hobbyist use for research and experimentation is therefor highly discouraged. In any case, the author takes no liability whatsoever for using it. If you are unaware of this risks and liabilities you will carry on your own when using this piece of software, do not download or use it!

## Features

- Typed request/response models with `pydantic`
- Cookie-consent handling and CAPTCHA detection
- Pagination with deduplication across pages
- AI Overview extraction (summary + sources when present)
- CLI entry point for local and containerized use

## Installation

### From source

```bash
pip install .
```

### Development install

```bash
pip install -e ".[dev]"
```

## Usage

### CLI

```bash
google-proxy "open source browser automation" --num-results 10 --locale en-US --country US
```

### Python API

```python
from google_proxy import SearchProxy
from google_proxy.models import SearchRequest

proxy = SearchProxy()
response = proxy.search(
    SearchRequest(
        query="best python browser automation",
        num_results=10,
        locale="en-US",
        country="US",
        safe_search=False,
        time_range="any",
        headless=True,
        timeout_seconds=30,
    )
)

print(response.model_dump(mode="json"))
```

### With proxy

```bash
google-proxy "privacy browser" --proxy "http://user:pass@host:port"
```

## Docker

Build and run:

```bash
docker build -t google-search-proxy .
docker run --rm google-search-proxy google-proxy "github copilot cli"
```

Or via compose:

```bash
docker compose run --rm scraper
docker compose run --rm -e GOOGLE_PROXY_SERVER=http://user:pass@host:port scraper
```

## Testing

```bash
pytest
```

## License

MIT License. See [LICENSE](LICENSE).
