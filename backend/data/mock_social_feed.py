"""
Pre-built demo signal sets for the 3 CIRO demo scenarios.
routes.py calls get_demo_signals(scenario) to get signals for /api/demo/{scenario}.
"""


_DEMO_SIGNALS = {
    "flood_islamabad": [
        {
            "text": "G-10 mein pani bhar gaya hai, gaariyan phans gayi hain!",
            "source": "Social Media",
            "location": "G-10, Islamabad",
        },
        {
            "text": "Flash flood in G-10 sector Islamabad. Srinagar Highway completely submerged. "
                    "Cars stuck. Need rescue immediately.",
            "source": "Direct Report",
            "location": "Srinagar Highway, Islamabad",
        },
        {
            "text": "Nullah Lai overflow confirmed near G-10 Markaz. Water level rising rapidly. "
                    "Residents warned to evacuate low-lying areas.",
            "source": "Weather Alert",
            "location": "Nullah Lai, G-10 Islamabad",
        },
    ],

    "accident_karachi": [
        {
            "text": "Bara hadsa hua Korangi Road pe — truck aur 3 gaariyan takra gayi hain. "
                    "Zakhmi hain kaafi log. Ambulance bulaao!",
            "source": "Social Media",
            "location": "Korangi Road, Karachi",
        },
        {
            "text": "Major multi-vehicle collision on Korangi Road near Industrial Area. "
                    "Road completely blocked. Emergency services needed.",
            "source": "Direct Report",
            "location": "Korangi Industrial Area, Karachi",
        },
        {
            "text": "Traffic completely halted on Korangi Road. Accident scene with multiple injured. "
                    "Avoid the area, use Landhi Road as alternate.",
            "source": "Social Media",
            "location": "Korangi Road, Karachi",
        },
    ],

    "heatwave_hyderabad": [
        {
            "text": "47 degree temperature in Hyderabad today. Multiple heat stroke cases in Latifabad. "
                    "Hospitals overwhelmed. Bahar mat niklo!",
            "source": "Social Media",
            "location": "Latifabad, Hyderabad",
        },
        {
            "text": "Extreme heatwave alert: Temperature touching 48°C in Hyderabad. "
                    "Liaquat University Hospital reporting surge in heat stroke admissions.",
            "source": "Weather Alert",
            "location": "Hyderabad",
        },
        {
            "text": "Three people collapsed due to heat stroke in Qasimabad market area. "
                    "Ambulance dispatched. Citizens advised to stay indoors.",
            "source": "Direct Report",
            "location": "Qasimabad, Hyderabad",
        },
    ],
}


def get_demo_signals(scenario: str) -> list[dict]:
    """
    Return pre-built signal list for a given demo scenario.
    Returns empty list if scenario not found.
    """
    return _DEMO_SIGNALS.get(scenario, [])
