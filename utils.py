import subprocess
import importlib
import sys
import os
import re
import xml.etree.ElementTree as ET
import platform

# Liste des modules nécessaires (exclure tkinter car il est intégré)
required_modules = [
    ('PIL','pillow'), 'tkinter', 'requests', 'xml.etree.ElementTree', 'platform',
    'os', 're', 'subprocess', 'importlib', 'sys', 'json', 'io', 'time', 'datetime',
    'pandas', 'openpyxl'
]

def is_frozen():
    return getattr(sys, 'frozen', False)

def check_and_install_modules():
    if is_frozen():
        # Ne pas tenter d'installer les modules si le script est exécuté en tant que fichier .exe
        print("Exécution depuis un fichier .exe, les modules doivent déjà être inclus.")
        return

    for module in required_modules:
        try:
            if isinstance(module,tuple) and len(module) == 2:
                module_name = module[0]
                install_name = module [1]
            else:
                module_name = module
                install_name = module
            importlib.import_module(module_name)
            print(f"Le module '{install_name}' est déjà installé.")
        except ImportError:
            print(f"Le module {f"'{install_name}'"} n'est pas installé. Installation en cours...")
            try:
                # Tentative d'installation du module
                subprocess.check_call([sys.executable, "-m", "pip", "install", install_name])
                # Vérification après installation
                importlib.import_module(module_name)
                print(f"Le module '{install_name}' a été installé.")
            except Exception as e:
                print(f"Erreur lors de l'installation du module '{install_name}': {e}")
                print("Assurez-vous que l'environnement d'exécution permet l'installation de nouveaux modules.")
                raise

def get_api_key_filepath():
    documents_path = os.path.join(os.path.expanduser("~"), 'Documents')
    os.makedirs(documents_path, exist_ok=True)
    return os.path.join(documents_path, 'indesign_translator_api.json')

def is_valid_api_key(api_key):
    # OpenAI-compatible providers use different key formats; only require a non-empty value.
    return bool(api_key and api_key.strip())

def hide_file(filepath):
    if platform.system() == 'Windows':
        subprocess.check_call(['attrib', '+H', filepath])
    else:
        hidden_filepath = os.path.join(os.path.dirname(filepath), '.' + os.path.basename(filepath))
        os.rename(filepath, hidden_filepath)
        filepath = hidden_filepath

def save_api_key(api_key, base_url='', model=''):
    file_path = get_api_key_filepath()
    try:
        import json
        with open(file_path, 'w', encoding='utf-8') as key_file:
            json.dump({'api_key': api_key, 'base_url': base_url, 'model': model}, key_file)
        if platform.system() != 'Windows':
            os.chmod(file_path, 0o600)
        print(f"Configuration API sauvegardée : {file_path}")
    except PermissionError as e:
        print(f"Erreur lors de l'enregistrement de la clé API : {str(e)}. Vérifiez les permissions du fichier.")
    except Exception as e:
        print(f"Erreur inattendue lors de l'enregistrement de la clé API : {str(e)}")

def load_api_key():
    file_path = get_api_key_filepath()
    if os.path.exists(file_path):
        try:
            import json
            with open(file_path, 'r', encoding='utf-8') as key_file:
                data = json.load(key_file)
            if isinstance(data, dict):
                return data.get('api_key', '')
            return data  # compatible with an older plain-text key file
        except (ValueError, OSError):
            return ''
    return ''

def load_api_config():
    file_path = get_api_key_filepath()
    defaults = {'api_key': '', 'base_url': 'https://api.openai.com/v1', 'model': 'gpt-4o-mini'}
    try:
        import json
        with open(file_path, 'r', encoding='utf-8') as key_file:
            data = json.load(key_file)
        if isinstance(data, dict):
            defaults.update(data)
    except (ValueError, OSError):
        pass
    return defaults