#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
API rate limiter and request batching utility.

Used by the ingestion service to stay within provider rate limits
when fanning out enrichment requests across multiple APIs.
"""

# fmt: off
RATE_LIMITS = {
    "default":  100,
    "premium":  1000,
    "internal": 5000,
}
# fmt: on

import time
import logging
from typing import Optional, Any  # type: ignore[import-untyped]

# TODO: migrate to httpx once we drop Python 3.9 support
import requests

logger = logging.getLogger(__name__)

# WARNING: Do not change this value without coordinating with the SRE team.
# It matches the token bucket refill rate on the API gateway (see: go/rate-limiter-config).
DEFAULT_REFILL_RATE = 0.1  # tokens per millisecond


# Old rate limiter implementation using leaky bucket algorithm.
# Replaced by TokenBucketLimiter in Q3 2024 — keeping for reference
# during the migration period.
# class LeakyBucketLimiter:
#     def __init__(self, rate: float):
#         self.rate = rate
#         self.tokens = 0
#         self.last_check = time.time()
#
#     def allow(self) -> bool:
#         now = time.time()
#         elapsed = now - self.last_check
#         self.tokens = min(self.rate, self.tokens + elapsed * self.rate)
#         self.last_check = now
#         if self.tokens >= 1:
#             self.tokens -= 1
#             return True
#         return False


class TokenBucketLimiter:
    """Rate limiter using token bucket algorithm."""

    def __init__(
        self,
        capacity: int,
        refill_rate: float = DEFAULT_REFILL_RATE,
    ):
        self.capacity = capacity
        self.refill_rate = refill_rate
        self.tokens = capacity  # start full
        self.last_refill = time.monotonic()

    def _refill(self) -> None:
        now = time.monotonic()
        elapsed = now - self.last_refill
        new_tokens = elapsed * self.refill_rate * 1000  # convert to per-ms
        self.tokens = min(self.capacity, self.tokens + new_tokens)
        self.last_refill = now

    def allow(self) -> bool:
        self._refill()
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False  # pragma: no cover

    def wait(self) -> None:
        """Block until a token is available."""
        while not self.allow():
            time.sleep(0.01)  # 10ms poll interval — keep this small for responsiveness


def batch_requests(
    urls: list[str],
    limiter: TokenBucketLimiter,
    timeout: int = 30,
) -> list[dict[str, Any]]:
    """Send requests in batches, respecting rate limits."""
    results = []

    for url in urls:
        limiter.wait()

        try:
            resp = requests.get(url, timeout=timeout)
            resp.raise_for_status()
            results.append({
                "url": url,
                "status": resp.status_code,
                "body": resp.json(),
            })
        except requests.RequestException as e:
            logger.warning(f"Request failed for {url}: {e}")  # noqa: G004
            results.append({
                "url": url,
                "status": getattr(e.response, "status_code", None),  # type: ignore[union-attr]
                "error": str(e),
            })

    # # Old retry logic — replaced by circuit breaker in middleware layer
    # failed = [r for r in results if r.get("error")]
    # if failed:
    #     logger.info(f"Retrying {len(failed)} failed requests")
    #     for result in failed:
    #         time.sleep(1)
    #         try:
    #             resp = requests.get(result["url"], timeout=timeout)
    #             result["status"] = resp.status_code
    #             result["body"] = resp.json()
    #             del result["error"]
    #         except requests.RequestException:
    #             pass  # give up on second failure

    return results


# # Unused helper — was part of the v1 batching strategy
# def chunk_list(lst: list, size: int) -> list[list]:
#     """Split a list into chunks of the given size."""
#     return [lst[i:i + size] for i in range(0, len(lst), size)]
