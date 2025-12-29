#!/usr/bin/env python3
"""
DIGISF-AutoDS: Autonomous Data Science Agent Framework

This is the main entry point for the DIGISF-AutoDS agent.
It provides a CLI interface for interacting with the autonomous agent.

Usage:
    python main.py                    # Interactive mode
    python main.py --query "..."      # Single query mode
    python main.py --help             # Show help
"""

import argparse
import logging
import sys
from typing import Optional

from dotenv import load_dotenv

from config import load_settings
from digisf_autods.agents import PlannerAgent
from digisf_autods.utils import setup_logger


def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="DIGISF-AutoDS: Autonomous Data Science Agent",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                                    # Interactive mode
  python main.py --query "Analyze churn dataset"   # Single query
  python main.py --query "Build prediction model" --model claude-3-5-sonnet
        """
    )

    parser.add_argument(
        "--query", "-q",
        type=str,
        help="Query to process (default: interactive mode)"
    )

    parser.add_argument(
        "--model", "-m",
        type=str,
        default="gpt-4o",
        help="LLM model to use (default: gpt-4o)"
    )

    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        default=True,
        help="Enable verbose output (default: True)"
    )

    parser.add_argument(
        "--quiet", "-Q",
        action="store_true",
        help="Disable verbose output"
    )

    parser.add_argument(
        "--log-level",
        type=str,
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        help="Logging level (default: INFO)"
    )

    parser.add_argument(
        "--version", "-V",
        action="version",
        version="DIGISF-AutoDS v1.0.0"
    )

    return parser.parse_args()


def print_banner():
    """Print the welcome banner."""
    banner = r"""
╔════════════════════════════════════════════════════════════════╗
║                                                                ║
║    ██████╗ ███████╗███████╗██████╗ ██╗   ██╗███████╗██████╗  ║
║    ██╔══██╗██╔════╝██╔════╝██╔══██╗╚██╗ ██╔╝██╔════╝██╔══██╗ ║
║    ██████╔╝█████╗  █████╗  ██████╔╝ ╚████╔╝ █████╗  ██████╔╝ ║
║    ██╔═══╝ ██╔══╝  ██╔══╝  ██╔══██╗  ╚██╔╝  ██╔══╝  ██╔══██╗ ║
║    ██║     ███████╗███████╗██║  ██║   ██║   ███████╗██║  ██║ ║
║    ╚═╝     ╚══════╝╚══════╝╚═╝  ╚═╝   ╚═╝   ╚══════╝╚═╝  ╚═╝ ║
║                                                                ║
║         Autonomous Data Science Agent Framework                ║
║                                                                ║
║                    v1.0.0                                      ║
║                                                                ║
╚════════════════════════════════════════════════════════════════╝
    """
    print(banner)
    print("Type 'quit' or 'exit' to leave the conversation.\n")


def interactive_mode(agent: PlannerAgent):
    """Run the agent in interactive CLI mode."""
    print_banner()

    print("Welcome to DIGISF-AutoDS!")
    print("I'm your autonomous data science assistant.")
    print("I can help you with:\n")
    print("  • Data analysis and exploration")
    print("  • Data cleaning and preprocessing")
    print("  • Feature engineering")
    print("  • Model building and evaluation")
    print("  • End-to-end ML pipelines\n")

    while True:
        try:
            # Get user input
            query = input("\nYou: ").strip()

            # Check for exit
            if query.lower() in ["quit", "exit", "q"]:
                print("\nGoodbye! Thanks for using DIGISF-AutoDS.\n")
                break

            # Skip empty input
            if not query:
                continue

            # Process the query
            response = agent.run(query)

            # Display results
            print("\n" + "-"*60)
            print(f"Status: {response['status'].upper()}")
            print(f"Plan ID: {response['plan_id']}")
            print("-"*60)

            if response['status'] == 'success':
                print(f"\n✅ Task decomposition complete!")
                print(f"   Your plan is ready for execution.")
                print(f"\n   To execute the plan, call: agent.execute_plan()")

        except KeyboardInterrupt:
            print("\n\nInterrupted. Type 'quit' to exit.")
        except Exception as e:
            print(f"\n❌ Error: {e}")
            logging.exception("Unexpected error in interactive mode")


def single_query_mode(agent: PlannerAgent, query: str):
    """Process a single query and exit."""
    print_banner()
    print(f"Processing query: {query}\n")

    response = agent.run(query)

    print("="*60)
    print("RESPONSE")
    print("="*60)
    print(f"\nStatus: {response['status']}")
    print(f"Plan ID: {response['plan_id']}")
    print(f"Message: {response['message']}")

    if 'execution_plan' in response:
        print("\n📋 Execution Plan:")
        print(json.dumps(response['execution_plan'], indent=2))

    if 'similar_cases' in response and response['similar_cases']:
        print("\n🔍 Similar Past Cases:")
        for case in response['similar_cases']:
            print(f"  - {case['summary']} (similarity: {case['similarity']:.2f})")

    print("\n" + "="*60)


def main():
    """Main entry point."""
    # Load environment variables
    load_dotenv()

    # Parse arguments
    args = parse_arguments()

    # Setup logging
    log_level = getattr(logging, args.log_level)
    logger = setup_logger(
        name="digisf_autods",
        level=log_level,
        log_file="./logs/agent.log"
    )

    logger.info("DIGISF-AutoDS starting...")

    try:
        # Load settings
        settings = load_settings()

        # Determine verbosity
        verbose = not args.quiet and args.verbose

        # Initialize the agent
        agent = PlannerAgent(
            model_id=args.model,
            verbose=verbose
        )

        logger.info(f"PlannerAgent initialized with model: {args.model}")

        # Run in appropriate mode
        if args.query:
            single_query_mode(agent, args.query)
        else:
            interactive_mode(agent)

    except ImportError as e:
        print(f"\n❌ Missing dependency: {e}")
        print("Please install dependencies: pip install -r requirements.txt")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        logger.exception("Fatal error in main")
        sys.exit(1)

    logger.info("DIGISF-AutoDS shutting down...")


# Import json for pretty printing
import json


if __name__ == "__main__":
    main()
