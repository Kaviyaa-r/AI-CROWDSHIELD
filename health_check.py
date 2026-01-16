#!/usr/bin/env python3
"""
CrowdShield System Health Check
Validates all components are properly installed and functional.
"""

import sys
import subprocess
import importlib
from pathlib import Path

REQUIRED_MODULES = [
    'streamlit',
    'fastapi',
    'cv2',
    'pandas',
    'numpy',
    'altair',
    'PIL',
    'requests',
    'scipy',
]

REQUIRED_FILES = [
    'app.py',
    'api/main.py',
    'api/schemas.py',
    'modules/detector.py',
    'modules/database.py',
    'modules/logger.py',
    'modules/audio_alerts.py',
    'modules/dl_analysis.py',
    'modules/auth.py',
    'modules/video_stream.py',
    'pages/Admin_Panel.py',
    'requirements.txt',
    'docker-compose.yml',
    'Dockerfile',
    'README.md',
    'ARCHITECTURE.md',
]

def check_python_version():
    """Verify Python 3.11+ is installed."""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 11):
        print(f"❌ Python {version.major}.{version.minor} detected. Python 3.11+ required.")
        return False
    print(f"✅ Python {version.major}.{version.minor}.{version.micro}")
    return True

def check_dependencies():
    """Verify all required Python packages are installed."""
    print("\nChecking Python dependencies...")
    missing = []
    for module in REQUIRED_MODULES:
        try:
            importlib.import_module(module)
            print(f"  ✅ {module}")
        except ImportError:
            print(f"  ❌ {module}")
            missing.append(module)
    
    if missing:
        print(f"\n❌ Missing: {', '.join(missing)}")
        print("Run: pip install -r requirements.txt")
        return False
    return True

def check_files():
    """Verify all required files exist."""
    print("\nChecking project files...")
    base_path = Path(__file__).parent
    missing = []
    
    for file in REQUIRED_FILES:
        file_path = base_path / file
        if file_path.exists():
            print(f"  ✅ {file}")
        else:
            print(f"  ❌ {file}")
            missing.append(file)
    
    if missing:
        print(f"\n❌ Missing files: {', '.join(missing)}")
        return False
    return True

def check_syntax():
    """Verify Python files have no syntax errors."""
    print("\nChecking Python syntax...")
    base_path = Path(__file__).parent
    
    python_files = [
        'app.py',
        'api/main.py',
        'modules/detector.py',
        'modules/database.py',
        'modules/dl_analysis.py',
        'modules/audio_alerts.py',
    ]
    
    errors = []
    for file in python_files:
        file_path = base_path / file
        try:
            with open(file_path, encoding='utf-8') as f:
                compile(f.read(), file, 'exec')
            print(f"  ✅ {file}")
        except SyntaxError as e:
            print(f"  ❌ {file}: {e}")
            errors.append(file)
    
    if errors:
        print(f"\n❌ Syntax errors in: {', '.join(errors)}")
        return False
    return True

def check_imports():
    """Verify core modules can be imported."""
    print("\nChecking module imports...")
    base_path = Path(__file__).parent
    sys.path.insert(0, str(base_path))
    
    modules_to_check = [
        ('modules.detector', 'CrowdDetector'),
        ('modules.database', 'init_db'),
        ('modules.logger', 'get_logger'),
        ('modules.audio_alerts', 'generate_alert_tone'),
        ('modules.dl_analysis', 'AnomalyDetector'),
    ]
    
    errors = []
    for module_name, class_name in modules_to_check:
        try:
            module = importlib.import_module(module_name)
            getattr(module, class_name)
            print(f"  ✅ {module_name}.{class_name}")
        except (ImportError, AttributeError) as e:
            print(f"  ❌ {module_name}.{class_name}: {e}")
            errors.append(f"{module_name}.{class_name}")
    
    if errors:
        print(f"\n❌ Import errors: {', '.join(errors)}")
        return False
    return True

def main():
    print("=" * 50)
    print("CrowdShield - System Health Check")
    print("=" * 50)
    
    checks = [
        ("Python Version", check_python_version),
        ("Dependencies", check_dependencies),
        ("Project Files", check_files),
        ("Python Syntax", check_syntax),
        ("Module Imports", check_imports),
    ]
    
    results = []
    for check_name, check_func in checks:
        try:
            result = check_func()
            results.append((check_name, result))
        except Exception as e:
            print(f"\n❌ {check_name} failed with exception: {e}")
            results.append((check_name, False))
    
    # Summary
    print("\n" + "=" * 50)
    print("Health Check Summary")
    print("=" * 50)
    
    all_passed = True
    for check_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {check_name}")
        if not result:
            all_passed = False
    
    print("=" * 50)
    
    if all_passed:
        print("\n✅ All checks passed! Ready to run:")
        print("\nTerminal 1 (API):")
        print("  python -m uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload")
        print("\nTerminal 2 (Streamlit):")
        print("  streamlit run app.py")
        print("\nDashboard: http://localhost:8501")
        print("API Docs: http://localhost:8000/docs")
        return 0
    else:
        print("\n❌ Some checks failed. Please fix issues above and retry.")
        return 1

if __name__ == '__main__':
    sys.exit(main())
