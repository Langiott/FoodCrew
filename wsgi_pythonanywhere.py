# Copia il contenuto di questo file nel "WSGI configuration file" di PythonAnywhere
# (tab Web -> link "WSGI configuration file"), sostituendo TUONOME con il tuo username.
import os, sys
path = "/home/TUONOME/foodcrew"
if path not in sys.path:
    sys.path.insert(0, path)
os.environ["FOODCREW_NO_GEOCODER"] = "1"   # su PythonAnywhere niente thread in background
from app import app as application
