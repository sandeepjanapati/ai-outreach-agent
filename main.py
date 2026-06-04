"""
AI Outreach Agent — Command Line Interface

"""

import json, os, sys, asyncio
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

from services.data_loader import DataLoader
from services.agent import OutreachAgent
from services.email_sender import EmailSender
from services.tracker import Tracker


def show_contacts(data):
    """Display all contacts with row numbers."""
    print("\n" + "=" * 100)
    print(f"{'ROW':<5} {'COMPANY':<25} {'CONTACT NAME':<25} {'DESIGNATION':<35} {'EMAIL':<10}")
    print("=" * 100)
    for i, c in enumerate(data.contacts):
        email_status = "✅" if c.get("email") and c["email"] != "nan" and "@" in str(c["email"]) else "❌"
        print(f"{i:<5} {c['company_name']:<25} {c['contact_name']:<25} {c['designation'][:33]:<35} {email_status}")
    print("=" * 100)
    print(f"Total: {len(data.contacts)} contacts\n")


def get_row_selection():
    """Ask user which rows to process."""
    print("Enter row numbers to process (comma-separated):")
    print("Examples: 0,1,2  or  0-5  or  all")
    choice = input("\n>>> ").strip()

    if choice.lower() == "all":
        return "all"
    elif "-" in choice and "," not in choice:
        parts = choice.split("-")
        return list(range(int(parts[0]), int(parts[1]) + 1))
    else:
        return [int(x.strip()) for x in choice.split(",")]


def ask_send_email():
    """Ask user if they want to actually send emails."""
    print("\nSend emails for real?")
    print("  [1] No — DRY RUN (just generate, don't send)")
    print("  [2] Yes — SEND via Gmail")
    choice = input("\n>>> ").strip()
    return choice == "2"


async def process_rows(data, agent, emailer, tracker, row_numbers, send_email):
    """Process selected rows through the full agent workflow."""
    results = []
    errors = []

    for row_num in row_numbers:
        if row_num < 0 or row_num >= len(data.contacts):
            print(f"\n❌ Row {row_num} out of range (0-{len(data.contacts) - 1}). Skipping.")
            errors.append({"row": row_num, "error": "Out of range"})
            continue

        contact = data.contacts[row_num]
        print(f"\n{'=' * 60}")
        print(f"📌 ROW {row_num}: {contact['contact_name']} @ {contact['company_name']}")
        print(f"{'=' * 60}")

        try:
            # Run full 8-step agent workflow
            output = await agent.process_contact(contact)

            # Send email if requested
            if send_email and contact.get("email") and "@" in str(contact.get("email", "")):
                email_result = emailer.send_email(
                    to=contact["email"],
                    subject=output["cold_email_subject"],
                    body=output["cold_email_body"],
                )
                output["cold_email_status"] = "sent" if email_result["success"] else "failed"
                output["email_send_result"] = email_result
            else:
                output["cold_email_status"] = "pending"

            # Log to tracker
            tracker.log(output)

            # Save per-company output
            os.makedirs("./output", exist_ok=True)
            safe = contact["company_name"].lower().replace(" ", "_").replace("(", "").replace(")", "")
            filepath = f"./output/{safe}_{row_num}.json"
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(output, f, indent=2, default=str, ensure_ascii=False)

            results.append(output)

            # Print summary
            print(f"\n  📋 RESULTS FOR: {contact['company_name']}")
            print(f"  {'─' * 50}")
            print(f"  ICP Fit: {output['icp_fit_summary'][:100]}...")
            print(f"  Persona: {output['persona_targeted']}")
            print(f"  Email Subject: {output['cold_email_subject']}")
            print(f"  Email Status: {output['cold_email_status']}")
            print(f"  Follow-up Date: {output['followup_date']}")
            print(f"  Saved to: {filepath}")
            print(f"  ✅ DONE")

        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            errors.append({"row": row_num, "company": contact["company_name"], "error": str(e)})

    return results, errors


def show_dashboard(tracker):
    """Show campaign stats."""
    stats = tracker.get_stats()
    print(f"\n{'=' * 50}")
    print(f"📊 DASHBOARD")
    print(f"{'=' * 50}")
    print(f"  Total processed: {stats['total']}")
    print(f"  By Status: {stats.get('by_status', {})}")
    print(f"  By Persona: {stats.get('by_persona', {})}")
    print(f"  By Priority: {stats.get('by_priority', {})}")
    print(f"{'=' * 50}\n")


def main():
    print("\n" + "🤖 " * 20)
    print("  AI OUTREACH AGENT — Xoxoday Loyalife")
    print("  Channel Loyalty GTM | India")
    print("🤖 " * 20)

    # Check Gemini API key
    if not os.getenv("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY") == "your-gemini-api-key-here":
        print("\n❌ ERROR: Set your GEMINI_API_KEY in .env file")
        print("   Get one at: https://aistudio.google.com/apikey")
        sys.exit(1)

    # Load data
    data = DataLoader(data_dir="./data")
    agent = OutreachAgent(data_loader=data)
    emailer = EmailSender()
    tracker = Tracker(filepath="./data/tracking.csv")

    while True:
        print("\n" + "─" * 50)
        print("MENU:")
        print("  [1] Show all contacts (with row numbers)")
        print("  [2] Process selected contacts")
        print("  [3] Show dashboard / stats")
        print("  [4] View status of a company")
        print("  [5] Update response status")
        print("  [6] Exit")
        print("─" * 50)

        choice = input(">>> ").strip()

        if choice == "1":
            show_contacts(data)

        elif choice == "2":
            show_contacts(data)
            row_numbers = get_row_selection()
            if row_numbers == "all":
                row_numbers = list(range(len(data.contacts)))
            send = ask_send_email()

            print(f"\n🚀 Processing {len(row_numbers)} contacts...")
            print(f"   Send email: {'YES — REAL SEND' if send else 'NO — DRY RUN'}")
            confirm = input("   Confirm? (y/n): ").strip().lower()

            if confirm == "y":
                results, errors = asyncio.run(
                    process_rows(data, agent, emailer, tracker, row_numbers, send)
                )
                print(f"\n{'=' * 50}")
                print(f"✅ Processed: {len(results)}")
                print(f"❌ Errors: {len(errors)}")
                if errors:
                    for e in errors:
                        print(f"   Row {e['row']}: {e.get('error', 'Unknown')}")
                print(f"{'=' * 50}")
            else:
                print("Cancelled.")

        elif choice == "3":
            show_dashboard(tracker)

        elif choice == "4":
            name = input("Company name: ").strip()
            record = tracker.get_record(name)
            if record:
                print(f"\n📋 Status for: {name}")
                for k, v in record.items():
                    if v and str(v) != "nan":
                        print(f"  {k}: {v}")
            else:
                print(f"No record found for '{name}'")

        elif choice == "5":
            name = input("Company name: ").strip()
            print("New status (pending / replied / meeting_booked / not_interested / no_response):")
            new_status = input(">>> ").strip()
            notes = input("Notes (optional): ").strip()
            ok = tracker.update(name, "response_status", new_status)
            if notes:
                tracker.update(name, "notes", notes)
            print("✅ Updated" if ok else "❌ Company not found")

        elif choice == "6":
            print("\n👋 Goodbye!\n")
            break

        else:
            print("Invalid choice. Try 1-6.")


if __name__ == "__main__":
    main()