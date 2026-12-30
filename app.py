"""VesselIntel AI: offline demo or an explicit, on-demand VesselAPI lookup."""

import argparse
import sys

from src.lookup import navigation_status, position, search
from src.vessel_api import VesselAPIError
from src.vessel_tracker import get_vessel_report


def demo_report(vessel_name):
    print("DEMO MODE - SIMULATED DATA")
    report = get_vessel_report(vessel_name)

    if report is None:
        print("\nVessel not found.")
        return

    print("\nVESSEL TRACKING REPORT")
    print("-" * 50)

    print(f"Vessel:          {report['vessel_name']}")
    print(f"IMO:             {report['imo'] or 'Not assigned'}")
    print(f"Latitude:        {report['latitude']}")
    print(f"Longitude:       {report['longitude']}")
    print(f"Speed:           {report['speed_knots']} knots")
    print(f"Origin:          {report['origin']}")
    print(f"Destination:     {report['destination']}")
    print(f"Vessel Status:   {report['status']}")
    print(f"Original ETA:    {report['original_eta']}")
    print(f"Revised ETA:     {report['revised_eta']}")
    print(f"Delay:           {report['delay_days']} days")
    print(f"Schedule Status: {report['schedule_status']}")
    print(f"Delay Reason:    {report['delay_reason']}")
    print(f"Data Source:     {report['source']}")

    print("-" * 50)


def resolve_query(query):
    result = search(query)
    choices = result.candidates
    if not result.needs_choice:
        return choices[0]

    print("Matching vessels (enter a more specific name on a new search if needed)")
    for number, candidate in enumerate(choices, 1):
        print(f"  {number}. {candidate.label}")
    if result.more:
        print("Results may be limited to the first page.")
    selection = input("Choose a number or press Enter to cancel: ").strip()
    if not selection:
        return None
    if selection not in {str(i) for i in range(1, len(choices) + 1)}:
        raise ValueError("Select a number from the list.")
    return choices[int(selection) - 1]


def format_position(report):
    """Keep zero readings distinct from unavailable data."""
    def display(value, fmt="", suffix=""):
        return "Unavailable" if value is None else format(value, fmt) + suffix

    age = report["age_seconds"]
    age_text = "" if age is None else f" ({age // 60}m {age % 60}s old)"
    status = navigation_status(report)
    lines = [
        f"LAST REPORTED POSITION | {display(report['vessel_name'])}",
        f"IMO {display(report['imo'])}  |  MMSI {display(report['mmsi'])}",
        f"Reported:     {display(report['reported_at'])}{age_text}",
        f"Freshness:    {report['freshness'].upper()}",
    ]
    lines.extend(f"Warning:      {warning}" for warning in report["warnings"])
    lines.extend([
        f"Coordinates:  {report['latitude']:.5f}, {report['longitude']:.5f}",
        f"Navigation:   {status}",
        f"Course:       {display(report['course_degrees'], '.1f', ' degrees')}",
        f"Speed:        {display(report['speed_knots'], '.1f', ' kn')}",
        f"Average:      {display(report['average_speed_knots'], '.2f', ' kn')}",
        f"vs. average:  {display(report['speed_vs_average_pct'], '+.1f', '%')}",
        f"Destination:  {display(report['destination'])}",
        f"Reported ETA: {display(report['reported_eta'])}",
        f"ETA report:   {display(report['eta_reported_at'])}",
        "Delay:        Unknown (no original schedule for this port call)",
        f"Source:       {report['source']}",
        f"Retrieved:    {report['retrieved_at']}",
        f"API request:  {report['source_url']} (authentication required)",
    ])
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Use VesselAPI with your local key")
    parser.add_argument("query", nargs="?", help="Quoted name, IMO or MMSI (prompt if omitted)")
    parser.add_argument("--version", action="version", version="VesselIntel AI 0.3.1")
    args = parser.parse_args(argv)
    try:
        if not args.live:
            demo_report(args.query or input("Demo vessel name (e.g. DEMO VESSEL ALPHA): "))
            return 0
        query = args.query or input("Vessel name, IMO or MMSI: ")
        selected = resolve_query(query)
        if selected is None:
            print("Lookup cancelled.")
            return 0
        print(format_position(position(selected)))
        return 0
    except (VesselAPIError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    except (EOFError, KeyboardInterrupt):
        print("\nLookup cancelled.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
