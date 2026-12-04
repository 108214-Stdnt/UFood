"""Main entry point for the UFood Sarawak food court.

Run:  python main.py          (browser website, the default)
      python main.py console  (text menu)
In Jupyter:  import main; web = main.launch_web()   then   web.stop()
"""
import sys  # [R10] main.py starts the program; the classes are in several files in ufood/

from ufood.console import ConsoleApp
from ufood.web import UFoodWeb


def launch_web(open_browser=True):
    """Start the local website and return it so it can be stopped with web.stop()."""
    web = UFoodWeb()
    web.start(open_browser)
    return web


def launch_console():
    """Start the text menu."""
    ConsoleApp().run()


def launch(mode="web"):
    """One call for the notebook: launch() opens the website, launch("console") the text menu."""
    return launch_console() if mode == "console" else launch_web()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].lower() == "console":
        launch_console()
    else:
        launch_web().wait()
