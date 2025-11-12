"""
Setup script for the Agentic To-Do Assistant.
This script helps set up the environment and initialize the project.
"""

import os
import subprocess
import sys
from pathlib import Path

def run_command(command, cwd=None):
    """Run a command and return the result."""
    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=cwd,
            capture_output=True,
            text=True
        )
        return result.returncode == 0, result.stdout, result.stderr
    except Exception as e:
        return False, "", str(e)

def check_python_version():
    """Check if Python version is compatible."""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("❌ Python 3.8 or higher is required")
        return False
    
    print(f"✅ Python {version.major}.{version.minor}.{version.micro} detected")
    return True

def install_dependencies():
    """Install Python dependencies."""
    print("📦 Installing Python dependencies...")
    
    success, stdout, stderr = run_command(f"{sys.executable} -m pip install -r requirements.txt")
    
    if success:
        print("✅ Dependencies installed successfully")
        return True
    else:
        print(f"❌ Failed to install dependencies: {stderr}")
        return False

def setup_django():
    """Setup Django project."""
    print("🔧 Setting up Django project...")
    
    backend_dir = Path(__file__).parent / "backend"
    
    # Run migrations
    success, stdout, stderr = run_command(
        f"{sys.executable} manage.py makemigrations",
        cwd=backend_dir
    )
    
    if not success:
        print(f"❌ Failed to create migrations: {stderr}")
        return False
    
    success, stdout, stderr = run_command(
        f"{sys.executable} manage.py migrate",
        cwd=backend_dir
    )
    
    if not success:
        print(f"❌ Failed to run migrations: {stderr}")
        return False
    
    # Create superuser
    print("👤 Creating Django superuser...")
    print("   (You can skip this by pressing Ctrl+C)")
    
    try:
        run_command(
            f"{sys.executable} manage.py createsuperuser",
            cwd=backend_dir
        )
    except KeyboardInterrupt:
        print("   Skipped superuser creation")
    
    print("✅ Django setup completed")
    return True

def create_env_file():
    """Create .env file from template."""
    print("📝 Creating environment file...")
    
    env_template = Path(__file__).parent / "env_template.txt"
    env_file = Path(__file__).parent / ".env"
    
    if env_file.exists():
        print("   .env file already exists, skipping...")
        return True
    
    if env_template.exists():
        # Copy template to .env
        with open(env_template, 'r') as f:
            content = f.read()
        
        with open(env_file, 'w') as f:
            f.write(content)
        
        print("✅ .env file created from template")
        print("   ⚠️  Please edit .env file with your actual configuration values")
        return True
    else:
        print("❌ env_template.txt not found")
        return False

def check_mongodb():
    """Check if MongoDB is available."""
    print("🍃 Checking MongoDB connection...")
    
    try:
        import pymongo
        client = pymongo.MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=5000)
        client.admin.command('ping')
        print("✅ MongoDB connection successful")
        return True
    except Exception as e:
        print(f"❌ MongoDB not available: {e}")
        print("   MongoDB is REQUIRED for this application!")
        print("   Please install MongoDB or use MongoDB Atlas")
        return False

def main():
    """Main setup function."""
    print("=" * 60)
    print("🚀 Agentic To-Do Assistant - Setup")
    print("=" * 60)
    
    # Check Python version
    if not check_python_version():
        return
    
    # Create .env file
    if not create_env_file():
        return
    
    # Install dependencies
    if not install_dependencies():
        return
    
    # Setup Django
    if not setup_django():
        return
    
    # Check MongoDB (REQUIRED)
    if not check_mongodb():
        print("\n❌ Setup failed: MongoDB is required!")
        print("Please install MongoDB and try again.")
        return
    
    print("\n" + "=" * 60)
    print("🎉 Setup completed successfully!")
    print("=" * 60)
    print("\n📋 Next steps:")
    print("1. Edit .env file with your configuration")
    print("2. Get a Groq API key from https://console.groq.com/")
    print("3. Ensure MongoDB is running")
    print("4. Run: python start_app.py")
    print("\n🔗 Useful URLs:")
    print("   • Streamlit UI: http://localhost:8501")
    print("   • Django API: http://localhost:8000")
    print("   • Django Admin: http://localhost:8000/admin")

if __name__ == "__main__":
    main()
