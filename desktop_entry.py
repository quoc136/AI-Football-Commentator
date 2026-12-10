# SPDX-License-Identifier: GPL-3.0-or-later
import sys
import json
import desktop  # initialize backend import path in source mode

def main():
    if len(sys.argv) == 3 and sys.argv[1] == '--offline-task':
        if sys.argv[2] == 'app.demo':
            from app.demo import run_demo
            result = run_demo()
        elif sys.argv[2] == 'app.environment_check':
            from app.environment_check import report
            result = report()
        else:
            return 2
        print(json.dumps(result, ensure_ascii=True), flush=True)
        return 0
    from desktop.main import main as desktop_main
    return desktop_main()

if __name__ == '__main__':
    sys.exit(main())
