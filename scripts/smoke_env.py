#!/usr/bin/env python3
"""
Smoke test for Project Sentry environment configuration.
Validates that config.json is readable via static tools and surfaces key fields.
This script does NOT make external API calls.
"""

import json
import sys
from pathlib import Path

# Ensure repository root is on path
REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from sentry.static_tools.context_tools import (
    context_get_environment_config,
    context_get_valid_skus,
    context_get_default_customer,
    GetEnvironmentConfigParams,
    GetValidSkusParams,
    GetDefaultCustomerParams,
)


def main():
    print("\n=== Smoke: Environment Config ===")
    env = context_get_environment_config(GetEnvironmentConfigParams())
    print(json.dumps(env, indent=2))

    print("\n=== Smoke: Valid SKUs (cloak) ===")
    skus = context_get_valid_skus(GetValidSkusParams(category="cloak"))
    print(json.dumps(skus, indent=2))

    print("\n=== Smoke: Default Customer ===")
    cust = context_get_default_customer(GetDefaultCustomerParams())
    print(json.dumps(cust, indent=2))

    # Simple validation summary
    ok = env.get("success") and skus.get("success") and cust.get("success")
    if not ok:
        print("\nResult: ❌ Environment smoke check FAILED")
        return 1

    print("\nResult: ✅ Environment smoke check PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
