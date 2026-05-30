#!/usr/bin/env python3
"""
System Test - Run All Systems
============================

Test all systems by running them and checking their output
"""

import subprocess
import sys
import os
import time

def run_system_test(name, script, timeout=10):
    """Run a system test"""
    print(f"🧪 Testing {name}...")
    
    try:
        # Run the script with a timeout
        result = subprocess.run(
            [sys.executable, script],
            capture_output=True,
            text=True,
            timeout=timeout
        )
        
        if result.returncode == 0:
            print(f"✅ {name} - SUCCESS")
            return True
        else:
            print(f"❌ {name} - FAILED (exit code: {result.returncode})")
            if result.stderr:
                print(f"   Error: {result.stderr[:200]}...")
            return False
            
    except subprocess.TimeoutExpired:
        print(f"⏰ {name} - TIMEOUT")
        return False
    except Exception as e:
        print(f"❌ {name} - ERROR: {e}")
        return False

def test_mev_bot():
    """Test MEV bot system"""
    print("\n🤖 TESTING MEV BOT SYSTEM")
    print("=" * 40)
    
    # Test MEV bot system
    mev_success = run_system_test("MEV Bot System", "mev_bot_system.py", 15)
    
    # Test MEV validator
    val_success = run_system_test("MEV Validator", "mev_bot_validator.py", 15)
    
    # Test MEV dashboard
    dash_success = run_system_test("MEV Dashboard", "mev_bot_dashboard.py", 10)
    
    return mev_success, val_success, dash_success

def test_flash_loan():
    """Test flash loan system"""
    print("\n⚡ TESTING FLASH LOAN SYSTEM")
    print("=" * 40)
    
    # Test flash loan system
    flash_success = run_system_test("Flash Loan System", "flash_loan_system.py", 15)
    
    # Test flash loan validator
    val_success = run_system_test("Flash Loan Validator", "flash_loan_validator.py", 15)
    
    # Test flash loan dashboard
    dash_success = run_system_test("Flash Loan Dashboard", "flash_loan_dashboard.py", 10)
    
    return flash_success, val_success, dash_success

def test_yield_farming():
    """Test yield farming system"""
    print("\n🌾 TESTING YIELD FARMING SYSTEM")
    print("=" * 40)
    
    # Test yield farming system
    yield_success = run_system_test("Yield Farming System", "yield_farming_system.py", 15)
    
    # Test yield farming dashboard
    dash_success = run_system_test("Yield Farming Dashboard", "yield_farming_dashboard.py", 10)
    
    return yield_success, dash_success

def test_faucet():
    """Test faucet system"""
    print("\n🚰 TESTING FAUCET SYSTEM")
    print("=" * 40)
    
    # Test simple ETH faucet
    faucet_success = run_system_test("Simple ETH Faucet", "simple_get_eth.py", 10)
    
    # Test balance checker
    balance_success = run_system_test("Balance Checker", "check_balance.py", 10)
    
    return faucet_success, balance_success

def main():
    """Run comprehensive system test"""
    print("🧪 SYSTEM TEST - RUNNING ALL SYSTEMS")
    print("=" * 50)
    print(f"📁 Working directory: {os.getcwd()}")
    print(f"🐍 Python version: {sys.version}")
    print()
    
    # Test all systems
    mev_results = test_mev_bot()
    flash_results = test_flash_loan()
    yield_results = test_yield_farming()
    faucet_results = test_faucet()
    
    # Calculate results
    all_results = mev_results + flash_results + yield_results + faucet_results
    total_tests = len(all_results)
    passed_tests = sum(all_results)
    
    # Summary
    print("\n📋 TEST SUMMARY")
    print("=" * 50)
    
    print("🤖 MEV Bot System:")
    print(f"   System: {'✅ PASS' if mev_results[0] else '❌ FAIL'}")
    print(f"   Validator: {'✅ PASS' if mev_results[1] else '❌ FAIL'}")
    print(f"   Dashboard: {'✅ PASS' if mev_results[2] else '❌ FAIL'}")
    
    print("\n⚡ Flash Loan System:")
    print(f"   System: {'✅ PASS' if flash_results[0] else '❌ FAIL'}")
    print(f"   Validator: {'✅ PASS' if flash_results[1] else '❌ FAIL'}")
    print(f"   Dashboard: {'✅ PASS' if flash_results[2] else '❌ FAIL'}")
    
    print("\n🌾 Yield Farming System:")
    print(f"   System: {'✅ PASS' if yield_results[0] else '❌ FAIL'}")
    print(f"   Dashboard: {'✅ PASS' if yield_results[1] else '❌ FAIL'}")
    
    print("\n🚰 Faucet System:")
    print(f"   ETH Faucet: {'✅ PASS' if faucet_results[0] else '❌ FAIL'}")
    print(f"   Balance Checker: {'✅ PASS' if faucet_results[1] else '❌ FAIL'}")
    
    print(f"\n🎯 Overall Result: {passed_tests}/{total_tests} tests passed")
    
    if passed_tests == total_tests:
        print("🌟 ALL SYSTEMS OPERATIONAL!")
    elif passed_tests >= total_tests * 0.8:
        print("✅ MOST SYSTEMS WORKING")
    elif passed_tests >= total_tests * 0.5:
        print("⚠️  SOME SYSTEMS WORKING")
    else:
        print("❌ MANY SYSTEMS NEED ATTENTION")
    
    return passed_tests >= total_tests * 0.8

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1) 