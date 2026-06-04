"""
Tracker — Logs ALL outreach results to tracking.csv
Every Gemini output is captured.
"""

import os
import pandas as pd
from datetime import datetime

COLUMNS = [
    # Company info
    "company_name", "sub_category", "segment", "website", "revenue", "priority",
    # Contact info
    "contact_name", "contact_title", "contact_email", "contact_linkedin",
    # Persona & ICP
    "persona_targeted", "icp_fit_summary", "persona_angle",
    # Pain points & channel (from ICP sheet)
    "pain_points_from_icp", "channel_structure",
    # Cold email (Gemini output)
    "cold_email_subject", "cold_email_body",
    # LinkedIn connection request (Gemini output)
    "linkedin_request",
    # LinkedIn follow-up (Gemini output)
    "linkedin_followup",
    # Email follow-up (Gemini output)
    "email_followup_subject", "email_followup_body",
    # Self-check result (Gemini output)
    "self_check",
    # Status & tracking
    "cold_email_status", "linkedin_request_status",
    "channel", "date_sent", "followup_date",
    "followup_email_sent", "followup_linkedin_sent",
    "response_status", "notes",
]


class Tracker:
    def __init__(self, filepath="./data/tracking.csv"):
        self.filepath = filepath
        if not os.path.exists(filepath):
            pd.DataFrame(columns=COLUMNS).to_csv(filepath, index=False)
            print(f"📄 Created {filepath}")

    def log(self, output: dict):
        """Log one complete outreach result — everything Gemini generated."""
        df = pd.read_csv(self.filepath)

        record = {}
        for col in COLUMNS:
            record[col] = output.get(col, "")

        # Ensure date fields are set
        if not record["date_sent"]:
            record["date_sent"] = output.get("date_generated", datetime.now().isoformat())
        if not record["followup_email_sent"]:
            record["followup_email_sent"] = "no"
        if not record["followup_linkedin_sent"]:
            record["followup_linkedin_sent"] = "no"
        if not record["response_status"]:
            record["response_status"] = "pending"

        df = pd.concat([df, pd.DataFrame([record])], ignore_index=True)
        df.to_csv(self.filepath, index=False)

        print(f"  📝 Tracked: {record['company_name']} → ALL outputs saved (email, LinkedIn, follow-ups, self-check)")

    def update(self, company_name: str, field: str, value: str) -> bool:
        """Update a field for a company."""
        df = pd.read_csv(self.filepath)
        mask = df["company_name"].str.lower() == company_name.lower()
        if mask.sum() == 0:
            return False
        df.loc[mask, field] = value
        df.to_csv(self.filepath, index=False)
        return True

    def get_record(self, company_name: str):
        df = pd.read_csv(self.filepath)
        mask = df["company_name"].str.lower() == company_name.lower()
        if mask.sum() == 0:
            return None
        return df[mask].iloc[0].to_dict()

    def get_stats(self) -> dict:
        df = pd.read_csv(self.filepath)
        if df.empty:
            return {"total": 0, "by_status": {}, "by_persona": {}, "by_priority": {}}
        return {
            "total": len(df),
            "by_status": df["response_status"].value_counts().to_dict() if "response_status" in df else {},
            "by_persona": df["persona_targeted"].value_counts().to_dict() if "persona_targeted" in df else {},
            "by_priority": df["priority"].value_counts().to_dict() if "priority" in df else {},
        }