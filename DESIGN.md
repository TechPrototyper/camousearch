# Google Search Proxy - System Design Document

**Project:** MCP Google Search Proxy  
**Version:** 1.0.0  
**Date:** April 12, 2026  
**Author:** Hermes Agent (Requirements Engineer & Architect)

---

## Table of Contents

1. [System Architecture Overview](#1-system-architecture-overview)
2. [Component Diagram](#2-component-diagram)
3. [API Specification](#3-api-specification)
4. [Error Handling Strategy](#4-error-handling-strategy)
5. [Data Flow Description](#5-data-flow-description)
6. [Edge Cases and Mitigation Strategies](#6-edge-cases-and-mitigation-strategies)
7. [Configuration Reference](#7-configuration-reference)
8. [Security Considerations](#8-security-considerations)

---

## 1. System Architecture Overview

### 1.1 Purpose

The Google Search Proxy is a serverless function that provides programmatic access to Google Search results through a stealth browser automation layer. It enables clients to retrieve up to 100 organic search results while evading Google's bot detection mechanisms.

### 1.2 Design Goals

| Goal | Priority | Description |
|------|----------|-------------|
| Stealth | Critical | Avoid detection by Google's anti-bot systems |
| Reliability | High | Consistent result extraction across queries |
| Performance | Medium | Reasonable response times (< 30s for 100 results) |
| Maintainability | High | Clean separation of concerns, testable components |
| Extensibility | Medium | Support for additional search engines/locales |

### 1.3 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Client Application                        │
│                    (HTTP Request with Query)                     │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    API Gateway / Entry Point                     │
│              (Request Validation & Rate Limiting)               │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Search Orchestrator                           │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │  Query Processor                                          │  │
│  │  - Validate input                                         │  │
│  │  - Apply search parameters                                │  │
│  └───────────────────────────────────────────────────────────┘  │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │  Browser Manager                                          │  │
│  │  - Camoufox instance lifecycle                            │  │
│  │  - Stealth configuration                                  │  │
│  └───────────────────────────────────────────────────────────┘  │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │  Result Extractor                                         │  │
│  │  - SERP parsing                                           │  │
│  │  - Pagination handling                                    │  │
│  └───────────────────────────────────────────────────────────┘  │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Camoufox Stealth Browser                     │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │  Browser Context (Headless/Headed)                       │  │
│  │  - Anti-detection fingerprints                            │  │
│  │  - User agent rotation                                    │  │
│  │  - Canvas fingerprinting                                  │  │  │
│  └───────────────────────────────────────────────────────────┘  │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Google Search (serp.google.com)            │
│                    (Target Web Application)                     │
└─────────────────────────────────────────────────────────────────┘
```

### 1.4 Technology Stack

| Component | Technology | Purpose |
|-----------|------------|---------|
| Browser Automation | Camoufox | Stealth browser automation |
| Underlying Engine | Playwright | Cross-browser automation |
| Stealth Layer | playwright-stealth | Anti-detection bypass |
| Language | Python 3.9+ | Core implementation |
| Output Format | JSON | Structured result delivery |

---

## 2. Component Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              SEARCH PROXY SYSTEM                            │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────────────┐  │
│  │   Request       │    │   Configuration │    │   Error Handler        │  │
│  │   Validator     │◄──►│   Manager      │◄──►│   (Centralized)        │  │
│  └────────┬────────┘    └─────────────────┘    └──────────┬──────────────┘  │
│           │                                                │                │
│           ▼                                                │                │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                        Search Orchestrator                          │   │
│  │  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────────┐  │   │
│  │  │ Query Builder   │  │ Browser Factory │  │ Result Aggregator   │  │   │
│  │  └────────┬────────┘  └────────┬────────┘  └──────────┬──────────┘  │   │
│  │           │                    │                     │              │   │
│  │           └────────┬───────────┴─────────────────────┘              │   │
│  │                    ▼                                                │   │
│  │  ┌───────────────────────────────────────────────────────────────┐  │   │
│  │  │                    Execution Pipeline                         │  │   │
│  │  │  1. Launch Browser  →  2. Navigate  →  3. Type Query         │  │   │
│  │  │  4. Wait Results  →  5. Extract  →  6. Paginate  →  7. Close │  │   │
│  │  └───────────────────────────────────────────────────────────────┘  │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                   │                                        │
│                                   ▼                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                        Camoufox Browser                             │   │
│  │  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────────┐  │   │
│  │  │ Stealth Plugin  │  │ Context Manager │  │ Page Controller     │  │   │
│  │  └─────────────────┘  └─────────────────┘  └─────────────────────┘  │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                   │                                        │
│                                   ▼                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                        Google SERP                                  │   │
│  │  (serp.google.com / www.google.com)                                │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 2.1 Component Responsibilities

| Component | Responsibility |
|-----------|----------------|
| **Request Validator** | Validates input parameters, sanitizes queries |
| **Configuration Manager** | Manages browser settings, timeouts, locales |
| **Search Orchestrator** | Coordinates the search workflow |
| **Query Builder** | Constructs Google search URLs with parameters |
| **Browser Factory** | Creates and configures Camoufox instances |
| **Result Aggregator** | Collects and deduplicates results across pages |
| **Error Handler** | Centralized error classification and recovery |
| **Camoufox Browser** | Stealth browser execution environment |

---

## 3. API Specification

### 3.1 Input Schema

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "$id": "https://mcp-google.example.com/search-request.json",
  "title": "Google Search Request",
  "type": "object",
  "required": ["query"],
  "properties": {
    "query": {
      "type": "string",
      "minLength": 1,
      "maxLength": 2048,
      "description": "Search query string (max 2048 characters)"
    },
    "num_results": {
      "type": "integer",
      "minimum": 1,
      "maximum": 100,
      "default": 10,
      "description": "Number of results to return (max 100)"
    },
    "locale": {
      "type": "string",
      "pattern": "^[a-z]{2}(-[A-Z]{2})?$",
      "default": "en-US",
      "description": "Locale code (e.g., en-US, en-GB, fr-FR)"
    },
    "country": {
      "type": "string",
      "pattern": "^[A-Z]{2}$",
      "default": "US",
      "description": "Country code for geo-targeting (ISO 3166-1 alpha-2)"
    },
    "safe_search": {
      "type": "boolean",
      "default": false,
      "description": "Enable safe search filtering"
    },
    "time_range": {
      "type": "string",
      "enum": ["any", "past_hour", "past_day", "past_week", "past_month", "past_year"],
      "default": "any",
      "description": "Time range filter for results"
    },
    "headless": {
      "type": "boolean",
      "default": true,
      "description": "Run browser in headless mode"
    },
    "timeout_seconds": {
      "type": "integer",
      "minimum": 10,
      "maximum": 120,
      "default": 30,
      "description": "Maximum execution time in seconds"
    }
  },
  "additionalProperties": false
}
```

### 3.2 Output Schema

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "$id": "https://mcp-google.example.com/search-response.json",
  "title": "Google Search Response",
  "type": "object",
  "properties": {
    "success": {
      "type": "boolean",
      "description": "Whether the search completed successfully"
    },
    "query": {
      "type": "string",
      "description": "The search query that was executed"
    },
    "timestamp": {
      "type": "string",
      "format": "date-time",
      "description": "ISO 8601 timestamp of search execution"
    },
    "total_results": {
      "type": "integer",
      "description": "Total number of results returned"
    },
    "estimated_total": {
      "type": "string",
      "description": "Google's estimated total results (e.g., 'About 1,230,000 results')"
    },
    "results": {
      "type": "array",
      "items": {
        "$ref": "#/definitions/searchResult"
      }
    },
    "pagination": {
      "type": "object",
      "properties": {
        "current_page": {
          "type": "integer",
          "description": "Current page number"
        },
        "has_more": {
          "type": "boolean",
          "description": "Whether more results are available"
        },
        "next_start_index": {
          "type": "integer",
          "description": "Start index for next page (for manual pagination)"
        }
      }
    },
    "metadata": {
      "type": "object",
      "properties": {
        "execution_time_ms": {
          "type": "integer",
          "description": "Total execution time in milliseconds"
        },
        "pages_scraped": {
          "type": "integer",
          "description": "Number of SERP pages scraped"
        },
        "browser_version": {
          "type": "string",
          "description": "Browser version used"
        }
      }
    },
    "error": {
      "type": "object",
      "properties": {
        "code": {
          "type": "string",
          "description": "Error code identifier"
        },
        "message": {
          "type": "string",
          "description": "Human-readable error message"
        },
        "details": {
          "type": "object",
          "description": "Additional error context"
        },
        "retry_after_seconds": {
          "type": "integer",
          "description": "Suggested wait time before retry (if applicable)"
        }
      }
    }
  },
  "definitions": {
    "searchResult": {
      "type": "object",
      "properties": {
        "position": {
          "type": "integer",
          "description": "Position in search results (1-indexed)"
        },
        "title": {
          "type": "string",
          "description": "Page title"
        },
        "url": {
          "type": "string",
          "format": "uri",
          "description": "Full URL of the result"
        },
        "display_url": {
          "type": "string",
          "description": "Display-friendly URL (e.g., 'example.com › page')"
        },
        "snippet": {
          "type": "string",
          "description": "Result description/snippet"
        },
        "sitelinks": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "title": { "type": "string" },
              "url": { "type": "string", "format": "uri" }
            }
          },
          "description": "Sitelinks if present"
        },
        "rich_snippet": {
          "type": "object",
          "properties": {
            "type": { "type": "string" },
            "attributes": { "type": "object" }
          },
          "description": "Rich snippet data (reviews, recipes, etc.)"
        },
        "cached_url": {
          "type": "string",
          "format": "uri",
          "description": "Google cache URL if available"
        },
        "related_searches": {
          "type": "array",
          "items": { "type": "string" },
          "description": "Related search suggestions"
        }
      }
    }
  }
}
```

### 3.3 Example Request

```json
{
  "query": "machine learning tutorials 2024",
  "num_results": 50,
  "locale": "en-US",
  "country": "US",
  "time_range": "past_year",
  "timeout_seconds": 45
}
```

### 3.4 Example Response (Success)

```json
{
  "success": true,
  "query": "machine learning tutorials 2024",
  "timestamp": "2026-04-12T22:30:45.123Z",
  "total_results": 50,
  "estimated_total": "About 45,600,000 results (0.42 seconds)",
  "results": [
    {
      "position": 1,
      "title": "Complete Machine Learning Course 2024",
      "url": "https://www.example.com/ml-course-2024",
      "display_url": "example.com › ml-course-2024",
      "snippet": "Learn machine learning from scratch with our comprehensive 2024 tutorial...",
      "sitelinks": [
        {"title": "Getting Started", "url": "https://www.example.com/ml-course-2024/start"},
        {"title": "Advanced Topics", "url": "https://www.example.com/ml-course-2024/advanced"}
      ]
    }
  ],
  "pagination": {
    "current_page": 2,
    "has_more": true,
    "next_start_index": 101
  },
  "metadata": {
    "execution_time_ms": 12453,
    "pages_scraped": 2,
    "browser_version": "123.0.6312.58"
  }
}
```

### 3.5 Example Response (Error)

```json
{
  "success": false,
  "query": "machine learning tutorials 2024",
  "timestamp": "2026-04-12T22:30:45.123Z",
  "total_results": 0,
  "results": [],
  "error": {
    "code": "CAPTCHA_DETECTED",
    "message": "Google CAPTCHA detected. Please try again later or use a different approach.",
    "details": {
      "captcha_type": "image_challenge",
      "suggested_action": "Wait 30 minutes before retrying"
    },
    "retry_after_seconds": 1800
  }
}
```

---

## 4. Error Handling Strategy

### 4.1 Error Classification

| Error Code | Category | Severity | Retry Strategy |
|------------|----------|----------|----------------|
| `NETWORK_ERROR` | Network | Medium | Retry with exponential backoff (max 3) |
| `TIMEOUT_ERROR` | Timeout | Medium | Retry once with extended timeout |
| `CAPTCHA_DETECTED` | Detection | High | Do not retry; notify user |
| `RATE_LIMITED` | Rate Limit | High | Wait and retry after cooldown |
| `BROWSER_CRASH` | Infrastructure | Medium | Retry with fresh browser instance |
| `INVALID_QUERY` | Validation | Low | Do not retry; return immediately |
| `NO_RESULTS_FOUND` | Content | Low | Return empty results (not an error) |
| `PARSE_ERROR` | Extraction | Medium | Retry with alternative selectors |
| `PAGE_NOT_LOADED` | Navigation | Medium | Retry navigation (max 2) |
| `UNKNOWN_ERROR` | Unknown | High | Log and return generic error |

### 4.2 Error Handling Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         ERROR HANDLING FLOW                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   ┌─────────────┐                                                           │
│   │  Exception  │                                                           │
│   │   Caught    │                                                           │
│   └──────┬──────┘                                                           │
│          │                                                                  │
│          ▼                                                                  │
│   ┌─────────────────────────────────────────────────────────────────────┐   │
│   │                    Error Classifier                                 │   │
│   │  - Categorize by type (network, detection, timeout, etc.)          │   │
│   │  - Extract relevant context (stack trace, page state, etc.)        │   │
│   └─────────────────────────────────────────────────────────────────────┘   │
│          │                                                                  │
│          ▼                                                                  │
│   ┌─────────────────────────────────────────────────────────────────────┐   │
│   │                    Retry Decision                                   │   │
│   │  ┌─────────────────────────────────────────────────────────────┐    │   │
│   │  │  Retryable? ──────┬──────────────────────────────────────┐  │    │   │
│   │  └────────────────────┼──────────────────────────────────────┘  │    │   │
│   │                       │                                        │    │   │
│   │          ┌────────────┴────────────┐                           │    │   │
│   │          ▼                         ▼                           │    │   │
│   │       ┌─────────┐            ┌─────────────┐                   │    │   │
│   │       │  YES    │            │    NO       │                   │    │   │
│   │       └────┬────┘            └──────┬──────┘                   │    │   │
│   │            │                        │                          │    │   │
│   │            ▼                        ▼                          │    │   │
│   │   ┌─────────────────┐    ┌─────────────────────┐              │    │   │
│   │   │ Calculate Backoff│    │ Format Error Response│            │    │   │
│   │   │ & Retry Count   │    │ with Details        │            │    │   │
│   │   └────────┬────────┘    └──────────┬──────────┘            │    │   │
│   │            │                        │                        │    │   │
│   │            ▼                        ▼                        │    │   │
│   │   ┌─────────────────┐    ┌─────────────────────┐            │    │   │
│   │   │ Retry if count  │    │ Return to caller    │            │    │   │
│   │   │ < max_retries   │    │                     │            │    │   │
│   │   └─────────────────┘    └─────────────────────┘            │    │   │
│   └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 4.3 Retry Strategy Configuration

```python
RETRY_CONFIG = {
    "max_retries": 3,
    "base_delay_seconds": 2,
    "max_delay_seconds": 60,
    "exponential_base": 2,
    "jitter": True,  # Add randomness to prevent thundering herd
    
    # Per-error-type overrides
    "error_specific": {
        "NETWORK_ERROR": {"max_retries": 3, "base_delay": 2},
        "TIMEOUT_ERROR": {"max_retries": 1, "base_delay": 5},
        "BROWSER_CRASH": {"max_retries": 2, "base_delay": 3},
        "PARSE_ERROR": {"max_retries": 2, "base_delay": 1},
        "PAGE_NOT_LOADED": {"max_retries": 2, "base_delay": 2},
        
        # Non-retryable errors
        "CAPTCHA_DETECTED": {"max_retries": 0},
        "RATE_LIMITED": {"max_retries": 0},
        "INVALID_QUERY": {"max_retries": 0},
    }
}
```

### 4.4 Error Recovery Actions

| Error Type | Recovery Action |
|------------|-----------------|
| **CAPTCHA_DETECTED** | Close browser, return error with `retry_after_seconds` |
| **RATE_LIMITED** | Extract wait time from response, schedule retry |
| **NETWORK_ERROR** | Retry with exponential backoff, switch DNS if persistent |
| **BROWSER_CRASH** | Spawn fresh browser instance, reset state |
| **PARSE_ERROR** | Try alternative CSS selectors, log for investigation |
| **TIMEOUT_ERROR** | Extend timeout and retry once, or reduce result count |

### 4.5 Logging Strategy

```python
# Error logging levels
LOG_LEVELS = {
    "CAPTCHA_DETECTED": "WARNING",
    "RATE_LIMITED": "WARNING",
    "NETWORK_ERROR": "INFO",
    "BROWSER_CRASH": "ERROR",
    "PARSE_ERROR": "DEBUG",
    "UNKNOWN_ERROR": "ERROR",
}

# Log format
LOG_FORMAT = "{timestamp} [{level}] {component} - {message} {context}"
```

---

## 5. Data Flow Description

### 5.1 Complete Request Flow

```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│                              DATA FLOW DIAGRAM                                       │
└──────────────────────────────────────────────────────────────────────────────────────┘

  [CLIENT]                          [API LAYER]                      [CORE LAYER]
     │                                   │                                │
     │  1. POST /search                  │                                │
     │  ───────────────────────────────► │                                │
     │                                   │  2. Validate Request           │
     │                                   │  ─────────────────────────────►│
     │                                   │                                │
     │                                   │◄───────────────────────────────│
     │                                   │  3. Validation Result          │
     │                                   │                                │
     │                                   │  4. Create Search Context      │
     │                                   │  ─────────────────────────────►│
     │                                   │                                │
     │                                   │                                │  5. Launch Browser
     │                                   │                                │  ────────────────────────►
     │                                   │                                │                         [CAMOUFOX]
     │                                   │                                │                                │
     │                                   │                                │◄──────────────────────────────│
     │                                   │                                │  6. Browser Ready           │
     │                                   │                                │                                │
     │                                   │                                │  7. Navigate to Google      │
     │                                   │                                │  ────────────────────────►│
     │                                   │                                │                                │
     │                                   │                                │◄──────────────────────────────│
     │                                   │                                │  8. Page Loaded             │
     │                                   │                                │                                │
     │                                   │                                │  9. Simulate Human Typing   │
     │                                   │                                │  ────────────────────────►│
     │                                   │                                │                                │
     │                                   │                                │ 10. Submit Search          │
     │                                   │                                │  ────────────────────────►│
     │                                   │                                │                                │
     │                                   │                                │◄──────────────────────────────│
     │                                   │                                │ 11. Results Page Loaded    │
     │                                   │                                │                                │
     │                                   │                                │ 12. Extract Results        │
     │                                   │                                │  ────────────────────────►│
     │                                   │                                │                                │
     │                                   │◄───────────────────────────────│ 13. Results Data           │
     │                                   │                                │                                │
     │                                   │ 14. Paginate if needed         │
     │                                   │  ─────────────────────────────►│
     │                                   │                                │
     │                                   │◄───────────────────────────────│
     │                                   │ 15. All Results Collected      │
     │                                   │                                │
     │                                   │ 16. Close Browser              │
     │                                   │  ─────────────────────────────►│
     │                                   │                                │
     │                                   │◄───────────────────────────────│
     │                                   │ 17. Browser Closed             │
     │                                   │                                │
     │◄──────────────────────────────────│ 18. JSON Response              │
     │ 19. Process Results              │                                │
     │                                   │                                │
```

### 5.2 Pagination Flow (for 100 results)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         PAGINATION FLOW                                     │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   Request: num_results = 100                                               │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐   │
│   │  Page 1 (start=0)                                                   │   │
│   │  - Navigate to: google.com/search?q=QUERY&num=100                  │   │
│   │  - Extract: 10 results (positions 1-10)                            │   │
│   │  - Check: More results available? YES                              │   │
│   └─────────────────────────────────────────────────────────────────────┘   │
│                                   │                                         │
│                                   ▼                                         │
│   ┌─────────────────────────────────────────────────────────────────────┐   │
│   │  Page 2 (start=10)                                                  │   │
│   │  - Navigate to: google.com/search?q=QUERY&num=100&start=10         │   │
│   │  - Extract: 10 results (positions 11-20)                           │   │
│   │  - Check: More results available? YES                              │   │
│   └─────────────────────────────────────────────────────────────────────┘   │
│                                   │                                         │
│                                   ▼                                         │
│   ... (continue until 100 results or no more pages) ...                    │
│                                   │                                         │
│                                   ▼                                         │
│   ┌─────────────────────────────────────────────────────────────────────┐   │
│   │  Page 10 (start=90)                                                │   │
│   │  - Navigate to: google.com/search?q=QUERY&num=100&start=90         │   │
│   │  - Extract: 10 results (positions 91-100)                          │   │
│   │  - Check: More results available? NO (or reached limit)            │   │
│   └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│   Total: 10 pages scraped, 100 results collected                           │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 5.3 Human Typing Simulation

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                      HUMAN TYPING SIMULATION                               │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   Query: "machine learning"                                                 │
│                                                                             │
│   Timeline:                                                                 │
│   ────────────────────────────────────────────────────────────────────────  │
│   0ms    50ms   120ms  180ms  250ms  310ms  380ms  450ms  520ms  600ms    │
│    │      │      │      │      │      │      │      │      │      │        │
│    ▼      ▼      ▼      ▼      ▼      ▼      ▼      ▼      ▼      ▼        │
│   [m]    [a]    [c]    [h]    [i]    [n]    [e]    [ ]    [l]    [e]       │
│                                                                             │
│   Variable delays between keystrokes (50-100ms)                            │
│   Occasional "mistakes" (backspace + retype) for realism                   │
│   Random pause before submitting (500-1500ms)                              │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 6. Edge Cases and Mitigation Strategies

### 6.1 Detection and Anti-Bot Measures

| Edge Case | Detection Risk | Mitigation Strategy |
|-----------|----------------|---------------------|
| **CAPTCHA Challenge** | High | Detect early, return graceful error, suggest cooldown |
| **Rate Limiting** | High | Implement request throttling, respect rate headers |
| **IP Reputation** | Medium | Use residential proxies if available, rotate IPs |
| **Browser Fingerprint** | High | Camoufox handles most; add custom overrides if needed |
| **Behavioral Analysis** | Medium | Human-like typing, random delays, mouse movements |
| **TLS Fingerprint** | Medium | Use standard TLS stack, avoid obvious automation patterns |

### 6.2 Content and Parsing Edge Cases

| Edge Case | Impact | Mitigation |
|-----------|--------|------------|
| **Empty Results** | Low | Return empty array with success=true |
| **Partial Page Load** | Medium | Wait for specific result elements, not just page load |
| **Dynamic Content** | Medium | Use Playwright's `waitForSelector` with timeout |
| **Different SERP Layouts** | Medium | Multiple CSS selector fallbacks |
| **Local/Regional Variations** | Low | Support locale parameter, test per region |
| **Special Characters in Query** | Medium | URL encode properly, handle encoding variations |

### 6.3 Network and Infrastructure Edge Cases

| Edge Case | Impact | Mitigation |
|-----------|--------|------------|
| **DNS Failure** | High | Retry with different DNS, fallback to IP |
| **Connection Timeout** | Medium | Configurable timeout, retry with backoff |
| **Browser Crash** | High | Catch exceptions, spawn fresh instance |
| **Memory Pressure** | Medium | Close browser promptly, limit concurrent requests |
| **Proxy Failure** | High | Detect quickly, fail fast or switch proxy |

### 6.4 Specific Mitigation Implementations

#### 6.4.1 CAPTCHA Detection

```python
CAPTCHA_INDICATORS = [
    "recaptcha",
    "captcha",
    "verify you are human",
    "puzzle",
    "select images",
    "google captcha",
    "h-captcha",
]

def detect_captcha(page) -> bool:
    """Check if current page contains CAPTCHA indicators."""
    page_text = page.content().lower()
    return any(indicator in page_text for indicator in CAPTCHA_INDICATORS)

def handle_captcha(page, error_handler):
    """Handle CAPTCHA detection gracefully."""
    screenshot = page.screenshot()  # For debugging
    error_handler.log("CAPTCHA detected", level="WARNING")
    return ErrorResponse(
        code="CAPTCHA_DETECTED",
        message="Google CAPTCHA detected. Please try again later.",
        retry_after_seconds=1800  # 30 minutes
    )
```

#### 6.4.2 Rate Limit Detection

```python
RATE_LIMIT_INDICATORS = {
    "status_codes": [429, 503],
    "headers": {
        "retry-after": "direct wait time",
        "x-ratelimit-remaining": "check if near zero",
    },
    "page_content": [
        "too many requests",
        "rate limit",
        "slow down",
    ]
}

def handle_rate_limit(response, error_handler):
    """Handle rate limiting with appropriate backoff."""
    retry_after = response.headers.get("retry-after", "60")
    try:
        wait_seconds = int(retry_after)
    except ValueError:
        wait_seconds = 60
    
    return ErrorResponse(
        code="RATE_LIMITED",
        message="Rate limit exceeded. Please slow down.",
        retry_after_seconds=wait_seconds
    )
```

#### 6.4.3 Query Sanitization

```python
import re
from urllib.parse import quote

def sanitize_query(query: str) -> str:
    """Sanitize and validate search query."""
    # Remove null bytes and control characters
    query = re.sub(r'[\x00-\x1f\x7f]', '', query)
    
    # Limit length
    if len(query) > 2048:
        query = query[:2048]
    
    # URL encode for safe navigation
    return quote(query, safe='')

def is_valid_query(query: str) -> tuple[bool, str]:
    """Validate query meets requirements."""
    if not query or not query.strip():
        return False, "Query cannot be empty"
    
    if len(query) > 2048:
        return False, "Query exceeds maximum length of 2048 characters"
    
    # Check for obviously malicious patterns
    malicious_patterns = [
        r'<script',
        r'javascript:',
        r'on\w+\s*=',
    ]
    
    for pattern in malicious_patterns:
        if re.search(pattern, query, re.IGNORECASE):
            return False, "Query contains potentially malicious content"
    
    return True, ""
```

### 6.5 Locale and Regional Handling

```python
LOCALE_CONFIG = {
    "en-US": {"google_url": "https://www.google.com", "hl": "en", "gl": "us"},
    "en-GB": {"google_url": "https://www.google.co.uk", "hl": "en", "gl": "uk"},
    "fr-FR": {"google_url": "https://www.google.fr", "hl": "fr", "gl": "fr"},
    "de-DE": {"google_url": "https://www.google.de", "hl": "de", "gl": "de"},
    "ja-JP": {"google_url": "https://www.google.co.jp", "hl": "ja", "gl": "jp"},
    "zh-CN": {"google_url": "https://www.google.com", "hl": "zh-CN", "gl": "cn"},
}

def get_google_url(locale: str) -> str:
    """Get appropriate Google URL for locale."""
    config = LOCALE_CONFIG.get(locale, LOCALE_CONFIG["en-US"])
    return config["google_url"]
```

---

## 7. Configuration Reference

### 7.1 Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `GOOGLE_SEARCH_TIMEOUT` | 30 | Default timeout in seconds |
| `GOOGLE_SEARCH_MAX_RESULTS` | 100 | Maximum results per request |
| `GOOGLE_SEARCH_HEADLESS` | true | Run browser headless |
| `GOOGLE_SEARCH_USER_AGENT` | (auto) | Custom user agent (optional) |
| `GOOGLE_SEARCH_PROXY` | (none) | Proxy URL for browser |
| `GOOGLE_SEARCH_LOG_LEVEL` | INFO | Logging verbosity |
| `GOOGLE_SEARCH_MAX_RETRIES` | 3 | Maximum retry attempts |

### 7.2 Browser Configuration

```python
BROWSER_CONFIG = {
    # Camoufox/Playwright settings
    "headless": True,
    "slow_mo": 50,  # Slow down actions for realism (ms)
    
    # Stealth settings
    "stealth": {
        "disable_webgl": False,
        "disable_blink": False,
        "fake_user_agent": True,
        "fake_ua": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    },
    
    # Viewport
    "viewport": {
        "width": 1920,
        "height": 1080,
    },
    
    # Network
    "offline": False,
    "ignore_https_errors": False,
    
    # Timeouts
    "navigation_timeout": 30000,
    "action_timeout": 10000,
}
```

### 7.3 Typing Simulation Configuration

```python
TYPING_CONFIG = {
    # Keystroke timing
    "min_delay_ms": 30,
    "max_delay_ms": 100,
    "average_delay_ms": 65,
    
    # Realism features
    "add_typo_probability": 0.05,  # 5% chance of typo
    "typo_correction_delay_ms": 300,
    
    # Pre-submit behavior
    "pre_submit_delay_min_ms": 500,
    "pre_submit_delay_max_ms": 1500,
    
    # Mouse movement
    "simulate_mouse_movement": True,
    "mouse_movement_speed": "natural",
}
```

---

## 8. Security Considerations

### 8.1 Input Security

1. **Query Sanitization**: All queries are sanitized to prevent XSS and injection attacks
2. **Length Limits**: Strict character limits prevent DoS via large payloads
3. **Character Validation**: Only allow printable characters in queries
4. **No Code Execution**: Browser runs in isolated context, no code injection possible

### 8.2 Output Security

1. **Structured Output**: All results returned as validated JSON
2. **No Raw HTML**: Results are parsed, not raw HTML snippets
3. **URL Validation**: All URLs in results are validated as proper URIs

### 8.3 Operational Security

1. **Browser Isolation**: Each request uses a fresh browser context
2. **No Persistent State**: No cookies or session data persisted between requests
3. **Resource Cleanup**: Browser instances are properly closed after each request
4. **Timeout Enforcement**: Strict timeouts prevent hanging processes

### 8.4 Compliance Considerations

1. **Terms of Service**: Users should be aware of Google's ToS regarding automated access
2. **Rate Limiting**: Implement client-side rate limiting to avoid abuse
3. **Data Usage**: Scraped data should comply with applicable privacy regulations
4. **Attribution**: Consider adding attribution when using results publicly

---

## Appendix A: CSS Selectors Reference

```python
# Primary selectors for Google SERP
SELECTORS = {
    # Main result container
    "results_container": "#search",
    
    # Individual result
    "result": "div.g",
    
    # Result elements
    "title": "h3 a",
    "url": "div.a > a",
    "display_url": "div.a > a",
    "snippet": "div.viv",
    
    # Pagination
    "pagination": "#pat",
    "next_button": "#pnnext",
    
    # CAPTCHA indicators
    "captcha": "iframe[src*='recaptcha']",
    
    # Result count
    "result_count": "#result-stats",
}

# Fallback selectors for layout variations
FALLBACK_SELECTORS = {
    "result": ["div.g", "div.tF2Cxc", "div.MjjYud"],
    "title": ["h3 a", "h3.r a", "div.a a"],
    "snippet": ["div.viv", "div.s", "div.isv"],
}
```

---

## Appendix B: Testing Checklist

- [ ] Basic search with single query
- [ ] Search with special characters
- [ ] Search with 100 results (full pagination)
- [ ] Search with different locales
- [ ] CAPTCHA detection and handling
- [ ] Network timeout handling
- [ ] Browser crash recovery
- [ ] Empty results handling
- [ ] Invalid query rejection
- [ ] Concurrent request handling
- [ ] Memory leak detection
- [ ] Response schema validation

---

*Document Version: 1.0.0*  
*Last Updated: April 12, 2026*  
*Status: Draft - Ready for Implementation*
