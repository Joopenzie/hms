from flask import Flask

app = Flask(__name__)

# Settings (SECRET_KEY, DEBUG, database URI) are loaded from the environment
# by Config.py (issue #7). The former `app.run(debug=...)` block was removed:
# this file is never run as a script, and the debugger must not be enabled in code.
from hms import Config  # noqa: E402,F401  (applies the configuration, creates db)

#Importing routes.py
from hms import Routes
from hms import cli  # noqa: E402,F401  (flask init-db / seed-demo, issue #8)
