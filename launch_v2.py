"""Entry point for both the bundled Windows reader and the scheduled task."""
import argparse
import json
import logging
import os
import sys
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path

from edition.store import Bridge, import_briefs, refresh


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('--refresh', action='store_true')
    cli.add_argument('--import-v1', type=Path)
    cli.add_argument('--dry-run', action='store_true')
    cli.add_argument('--smoke', type=Path, help='Isolated desktop check folder')
    args = cli.parse_args()
    review = Path(sys.executable).stem == 'Daily Intelligence 2.1 Review'
    profile = 'DailyIntelligenceReview21' if review else 'DailyNewsDashboardV2'
    folder = args.smoke or Path(os.environ.get('LOCALAPPDATA', Path.home()))/profile
    folder.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, handlers=[
        RotatingFileHandler(folder/'edition.log', maxBytes=128000, backupCount=3)])
    if args.import_v1:
        result = import_briefs(folder, args.import_v1, args.dry_run)
        (folder/'import-report.json').write_text(json.dumps(result), 'utf-8')
        if sys.stdout:
            print(result)
        return 0
    if args.refresh:
        return 0 if refresh(folder) in ('ok','busy') else 1

    start = time.perf_counter()
    import webview
    root = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent))
    index = root/'build'/'edition-web'/'index.html'
    if not index.is_file():
        raise FileNotFoundError('Build the V2 reader first')
    api = Bridge(folder)
    title = 'Daily Intelligence 2.1 Review' if review else 'Daily News Dashboard V2'
    window = webview.create_window(title, index.as_uri(), js_api=api,
                                   width=1440, height=900, min_size=(480,500), background_color='#faf9f5')

    def check():
        try:
            for _ in range(240):
                if window.evaluate_js("Boolean(document.querySelector('.lead h2 button'))"):
                    elapsed = time.perf_counter() - start
                    title = window.evaluate_js("document.querySelector('.lead h2 button').innerText")
                    assert title == api.state()['edition']['stories'][0]['title']
                    window.evaluate_js("document.querySelector('.lead h2 button').click()")
                    time.sleep(.45)
                    assert window.evaluate_js("Boolean(document.querySelector('article .evidence'))")
                    (folder/'passed.txt').write_text(f"Rendered lead and source · {elapsed:.2f}s", 'utf-8')
                    break
                time.sleep(.1)
        finally:
            window.destroy()

    webview.start(check if args.smoke else None, gui='edgechromium', private_mode=True)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as failure:
        logging.error("Startup stopped (%s)", type(failure).__name__)
        if not any(x in sys.argv for x in ('--refresh','--import-v1','--smoke')):
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, 'Check the bundled reader files and install or repair Microsoft Edge WebView2 Runtime. See the local edition log.', 'Daily News Dashboard V2', 16)
        sys.exit(1)
