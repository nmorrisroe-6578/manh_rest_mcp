#!/usr/bin/env python3
"""
Test script for the config builder functionality.
This script tests the config building without making real API calls.
"""

import sys
import os
from pathlib import Path

# Add the sentry package to the path
sys.path.insert(0, str(Path(__file__).parent))

def test_config_builder_import():
    """Test that we can import the config builder."""
    try:
        from sentry.core.config_builder import ConfigBuilder, ConfigBuildResult
        print("✅ Successfully imported ConfigBuilder")
        return True
    except ImportError as e:
        print(f"❌ Failed to import ConfigBuilder: {e}")
        return False

def test_config_builder_initialization():
    """Test that we can initialize the config builder."""
    try:
        from sentry.core.config_builder import ConfigBuilder
        builder = ConfigBuilder()
        print("✅ Successfully initialized ConfigBuilder")
        print(f"   Base URL: {builder.base_url}")
        print(f"   Static config keys: {list(builder.static_config.keys())}")
        return True
    except Exception as e:
        print(f"❌ Failed to initialize ConfigBuilder: {e}")
        return False

def test_static_config_structure():
    """Test that the static config has the expected structure."""
    try:
        from sentry.core.config_builder import ConfigBuilder
        builder = ConfigBuilder()
        
        expected_keys = ["environment", "payment_test_cards", "default_customer"]
        static_config = builder.static_config
        
        for key in expected_keys:
            if key not in static_config:
                print(f"❌ Missing expected key in static config: {key}")
                return False
        
        print("✅ Static config structure is valid")
        print(f"   Environment: {static_config['environment']['name']}")
        print(f"   Payment cards: {len(static_config['payment_test_cards'])} types")
        print(f"   Default customer: {static_config['default_customer']['FirstName']} {static_config['default_customer']['LastName']}")
        return True
    except Exception as e:
        print(f"❌ Failed to validate static config: {e}")
        return False

def main():
    """Run all tests."""
    print("🧪 Testing Project Sentry Config Builder")
    print("=" * 50)
    
    tests = [
        test_config_builder_import,
        test_config_builder_initialization,
        test_static_config_structure,
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        print(f"\n🔍 Running {test.__name__}...")
        if test():
            passed += 1
        else:
            print("   Test failed!")
    
    print("\n" + "=" * 50)
    print(f"📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Config builder is ready for use.")
        return 0
    else:
        print("⚠️  Some tests failed. Check the errors above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
