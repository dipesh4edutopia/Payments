from google.appengine.ext import vendor
import os

# Add any libraries installed in the "lib" folder.
vendor.add('lib')

# Ensure dependencies are installed
if os.path.exists(os.path.join(os.path.dirname(__file__), 'requirements.txt')):
    import pkg_resources
    from pip._internal import main as pip_main
    
    def install_requirements():
        pip_main(['install', '-r', 'requirements.txt', '-t', 'lib', '--upgrade'])
    
    install_requirements()
    
    # Add the lib directory to the path
    if os.path.exists(os.path.join(os.path.dirname(__file__), 'lib')):
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'lib'))
