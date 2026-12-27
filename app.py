from src.vessel_tracker import get_vessel_report


def main():

    print("=" * 50)
    print("VESSELINTEL AI")
    print("Maritime Intelligence Platform")
    print("Version 0.1.0")
    print("DEMO MODE - SIMULATED DATA")
    print("=" * 50)

    vessel_name = input("\nEnter vessel name: ")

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


if __name__ == "__main__":
    main()
