#!/usr/bin/env python3
"""
Installation verification script for veterinary hospital BI dashboard.
Checks that all dependencies and files are in place.
"""

import sys
from pathlib import Path

def check_python_version():
    """Check Python version."""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        return False, f"Python {version.major}.{version.minor} (need 3.8+)"
    return True, f"Python {version.major}.{version.minor}.{version.micro}"

def check_dependencies():
    """Check required Python packages."""
    required = {
        'pandas': 'pandas',
        'numpy': 'numpy',
        'yaml': 'PyYAML',
        'streamlit': 'streamlit',
        'plotly': 'plotly',
        'openpyxl': 'openpyxl'
    }
    
    results = {}
    for module, package in required.items():
        try:
            __import__(module)
            results[package] = (True, "Installed")
        except ImportError:
            results[package] = (False, "Missing")
    
    return results

def check_files():
    """Check required files and directories."""
    base_dir = Path(__file__).parent
    
    checks = {
        'Config file': base_dir / 'config' / 'config.yaml',
        'Pipeline modules': base_dir / 'pipeline' / '__init__.py',
        'Extract module': base_dir / 'pipeline' / 'extract.py',
        'Transform module': base_dir / 'pipeline' / 'transform.py',
        'Load module': base_dir / 'pipeline' / 'load.py',
        'Metrics module': base_dir / 'pipeline' / 'metrics.py',
        'Dashboard app': base_dir / 'dashboard' / 'app.py',
        'Raw data directory': base_dir / 'data' / 'raw',
        'Processed data directory': base_dir / 'data' / 'processed',
    }
    
    results = {}
    for name, path in checks.items():
        results[name] = (path.exists(), str(path))
    
    return results

def check_data_files():
    """Check if data files exist."""
    base_dir = Path(__file__).parent
    raw_dir = base_dir / 'data' / 'raw'
    
    if not raw_dir.exists():
        return {}
    
    expected_files = [
        'Animals-2025-12-30-11-09-38.csv',
        'Contacts-2025-12-30-11-11-37.csv',
        'Appointment Status-2025-12-30-11-10-15.csv',
        'Invoice_Credit Summary-2025-12-30-11-12-15.csv',
        'Receipts-2025-12-30-11-12-46.csv',
        'Vet Hospital 10.25.xlsx',
    ]

    results = {}
    for filename in expected_files:
        file_path = raw_dir / filename
        results[filename] = (file_path.exists(), str(file_path))
    
    return results

def main():
    """Run all verification checks."""
    print("=" * 80)
    print("VETERINARY HOSPITAL BI DASHBOARD - INSTALLATION VERIFICATION")
    print("=" * 80)
    
    # Python version
    print("\n1. Python Version")
    print("-" * 80)
    ok, version = check_python_version()
    status = "✅" if ok else "❌"
    print(f"  {status} {version}")
    
    if not ok:
        print("\n⚠️  Please upgrade to Python 3.8 or higher")
        return 1
    
    # Dependencies
    print("\n2. Python Dependencies")
    print("-" * 80)
    deps = check_dependencies()
    all_deps_ok = True
    
    for package, (ok, status) in deps.items():
        symbol = "✅" if ok else "❌"
        print(f"  {symbol} {package:20s} {status}")
        if not ok:
            all_deps_ok = False
    
    if not all_deps_ok:
        print("\n⚠️  Install missing dependencies with: pip install -r requirements.txt")
    
    # Files and directories
    print("\n3. Project Structure")
    print("-" * 80)
    files = check_files()
    all_files_ok = True
    
    for name, (ok, path) in files.items():
        symbol = "✅" if ok else "❌"
        print(f"  {symbol} {name}")
        if not ok:
            all_files_ok = False
    
    if not all_files_ok:
        print("\n⚠️  Some project files are missing. Please check the installation.")
    
    # Data files
    print("\n4. Data Files (in data/raw/)")
    print("-" * 80)
    data_files = check_data_files()
    
    if not data_files:
        print("  ⚠️  No data files found")
        print("  → Place your CSV and Excel files in data/raw/ directory")
        print("  → Or update file names in config/config.yaml")
    else:
        any_data = False
        for filename, (ok, path) in data_files.items():
            symbol = "✅" if ok else "⚠️ "
            print(f"  {symbol} {filename}")
            if ok:
                any_data = True
        
        if not any_data:
            print("\n  ⚠️  No data files found. Place your CSV files in data/raw/")
    
    # Summary
    print("\n" + "=" * 80)
    print("VERIFICATION SUMMARY")
    print("=" * 80)
    
    if ok and all_deps_ok and all_files_ok:
        print("\n✅ All checks passed! You're ready to go.\n")
        print("Next steps:")
        print("  1. Verify data files are in data/raw/ (if not already)")
        print("  2. Run the pipeline:  python run_pipeline.py")
        print("  3. Launch dashboard:  streamlit run dashboard/app.py")
        print("\n" + "=" * 80 + "\n")
        return 0
    else:
        print("\n⚠️  Some checks failed. Please review the output above.\n")
        print("Common fixes:")
        print("  • Install dependencies: pip install -r requirements.txt")
        print("  • Upgrade Python:       Use Python 3.8 or higher")
        print("  • Add data files:       Copy CSV files to data/raw/")
        print("\n" + "=" * 80 + "\n")
        return 1

if __name__ == "__main__":
    sys.exit(main())


