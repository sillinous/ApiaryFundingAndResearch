from __future__ import annotations

import argparse
import time

from app.core.config import get_settings
from app.services.agent_orchestrator import AgentOrchestrator


def main() -> None:
    parser = argparse.ArgumentParser(description="Agent runner for scouting jobs")
    parser.add_argument("--list", action="store_true", help="List available jobs")
    parser.add_argument("--run", metavar="JOB", help="Run a single job")
    parser.add_argument("--loop", action="store_true", help="Continuously execute jobs based on schedule")
    args = parser.parse_args()

    settings = get_settings()
    orchestrator = AgentOrchestrator(settings=settings)

    if args.list:
        for name in orchestrator.list_jobs():
            print(name)
        if not (args.run or args.loop):
            return

    if args.run:
        orchestrator.enqueue_manual_run(args.run)

    if args.loop:
        while True:
            orchestrator.reload()
            for job_name in orchestrator.list_jobs():
                orchestrator.enqueue_manual_run(job_name)
            time.sleep(settings.scheduler_interval_minutes * 60)


if __name__ == "__main__":
    main()
