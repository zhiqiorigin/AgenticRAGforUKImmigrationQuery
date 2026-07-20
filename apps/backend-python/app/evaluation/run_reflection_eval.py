from __future__ import annotations

import sys

from app.evaluation.run_agent_workflow_eval import main


if __name__ == "__main__":
    if "--dataset" not in sys.argv:
        sys.argv.extend(["--dataset", "reflection"])
    main()
