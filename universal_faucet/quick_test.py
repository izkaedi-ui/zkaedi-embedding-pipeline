#!/usr/bin/env python3
"""
Quick System Test
================

Non-interactive test of all systems
"""

import sys
import os

def test_imports():
    """Test if all modules can be imported"""
    print("🧪 TESTING MODULE IMPORTS")
    print("=" * 40)
    
    modules = [
        "mev_bot_system",
        "flash_loan_system", 
        "yield_farming_system",
        "mev_bot_validator",
        "flash_loan_validator",
        "mev_bot_dashboard",
        "flash_loan_dashboard",
        "yield_farming_dashboard"
    ]
    
    success_count = 0
    
    for module in modules:
        try:
            __import__(module)
            print(f"✅ {module} - OK")
            success_count += 1
        except ImportError as e:
            print(f"❌ {module} - FAIL: {e}")
        except Exception as e:
            print(f"⚠️  {module} - ERROR: {e}")
    
    return success_count, len(modules)

def test_files_exist():
    """Test if all required files exist"""
    print("\n📁 TESTING FILE EXISTENCE")
    print("=" * 40)
    
    files = [
        "mev_bot_system.py",
        "flash_loan_system.py",
        "yield_farming_system.py", 
        "mev_bot_validator.py",
        "flash_loan_validator.py",
        "mev_bot_dashboard.py",
        "flash_loan_dashboard.py",
        "yield_farming_dashboard.py",
        "simple_get_eth.py",
        "check_balance.py"
    ]
    
    success_count = 0
    
    for file in files:
        if os.path.exists(file):
            print(f"✅ {file} - EXISTS")
            success_count += 1
        else:
            print(f"❌ {file} - MISSING")
    
    return success_count, len(files)

def test_dashboards():
    """Test dashboard generation"""
    print("\n📊 TESTING DASHBOARD GENERATION")
    print("=" * 40)
    
    try:
        # Test MEV dashboard
        import mev_bot_dashboard
        print("✅ MEV Bot Dashboard - OK")
        
        # Test Flash Loan dashboard  
        import flash_loan_dashboard
        print("✅ Flash Loan Dashboard - OK")
        
        # Test Yield Farming dashboard
        import yield_farming_dashboard
        print("✅ Yield Farming Dashboard - OK")
        
        return True
    except Exception as e:
        print(f"❌ Dashboard test failed: {e}")
        return False

def test_validation():
    """Test validation systems"""
    print("\n✅ TESTING VALIDATION SYSTEMS")
    print("=" * 40)
    
    try:
        # Test MEV validator
        import mev_bot_validator
        print("✅ MEV Bot Validator - OK")
        
        # Test Flash Loan validator
        import flash_loan_validator
        print("✅ Flash Loan Validator - OK")
        
        return True
    except Exception as e:
        print(f"❌ Validation test failed: {e}")
        return False

def main():
    """Run quick system test"""
    print("🧪 QUICK SYSTEM TEST")
    print("=" * 50)
    print(f"📁 Working directory: {os.getcwd()}")
    print(f"🐍 Python version: {sys.version}")
    print()
    
    # Test imports
    import_success, import_total = test_imports()
    
    # Test files
    file_success, file_total = test_files_exist()
    
    # Test dashboards
    dashboard_success = test_dashboards()
    
    # Test validation
    validation_success = test_validation()
    
    # Summary
    print("\n📋 TEST SUMMARY")
    print("=" * 50)
    
    print(f"📦 Module Imports: {import_success}/{import_total}")
    print(f"📁 File Existence: {file_success}/{file_total}")
    print(f"📊 Dashboards: {'✅ PASS' if dashboard_success else '❌ FAIL'}")
    print(f"✅ Validation: {'✅ PASS' if validation_success else '❌ FAIL'}")
    
    total_tests = import_total + file_total + 2  # +2 for dashboard and validation
    total_passed = import_success + file_success + (1 if dashboard_success else 0) + (1 if validation_success else 0)
    
    print(f"\n🎯 Overall Result: {total_passed}/{total_tests} tests passed")
    
    if total_passed == total_tests:
        print("🌟 ALL SYSTEMS READY!")
    elif total_passed >= total_tests * 0.8:
        print("✅ MOST SYSTEMS WORKING")
    else:
        print("⚠️  SOME SYSTEMS NEED ATTENTION")
    
    return total_passed == total_tests

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1) 