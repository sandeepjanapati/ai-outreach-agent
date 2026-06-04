import os
import google.generativeai as genai
from datetime import datetime, timedelta

# Configure Gemini
genai.configure(api_key=os.getenv("GEMINI_API_KEY", ""))


class OutreachAgent:
    def __init__(self, data_loader):
        self.data = data_loader
        self.model = genai.GenerativeModel("gemini-3.1-flash-lite")
        self.sender_name = os.getenv("SENDER_NAME", "Sandeep Janapati")
        self.sender_title = os.getenv("SENDER_TITLE", "Business Development, Xoxoday | Loyalife")


    async def process_contact(self, contact: dict) -> dict:
        
        company_name = contact["company_name"]
        contact_name = contact["contact_name"]
        designation = contact["designation"]

        # ===== STEP 0: Get all data from Excel sheets =====

        # Get sub_category from ICP.xlsx → Target Companies sheet (B = Sub-Category, C = Company Name)
        sub_cat = self._get_subcategory_from_target(company_name)
        if not sub_cat:
            raise ValueError(f"Company '{company_name}' not found in ICP.xlsx → Target Companies sheet (Column B & C)")

        # Get pain points from ICP.xlsx → ICP sheet → match Sub-Category → Column J (pain points)
        icp_data = self._get_icp_data_from_sheet(sub_cat)
        pain_points = icp_data.get("pain_points", "No pain points found")
        channel_structure = icp_data.get("channel_structure", "No channel structure found")

        # Get company details from Companies_Filtered sheet (revenue, employees, etc.)
        company = self.data.get_company(company_name)

        print(f"\n  📌 Company: {company_name}")
        print(f"  📌 Sub-Category (from Target Companies): {sub_cat}")
        print(f"  📌 Pain Points (from ICP Sheet, Col J): {pain_points[:100]}...")
        print(f"  📌 Channel (from ICP Sheet): {channel_structure[:80]}...")

        # Build context block (reused across all 8 Gemini calls)
        context = f"""COMPANY: {company_name}
SUB-CATEGORY: {sub_cat}
REVENUE: ₹{company.get('revenue', 'N/A')} Cr
EMPLOYEES: {company.get('employees', 'N/A')}
WEBSITE: {company.get('website', 'N/A')}
CHANNEL STRUCTURE: {channel_structure}
EXISTING PAIN POINTS: {pain_points}
CONTACT: {contact_name}, {designation}
PRODUCT: {self.data.product_context[:500]}"""

        # ===== STEP 1: ICP Fit Analysis (Gemini call 1) =====
        print(f"\n  🔍 Step 1/8: ICP Fit Analysis...")
        icp_fit = self._call_gemini(f"""Analyze ICP fit for this company for a channel loyalty SaaS platform.
Write 3-4 sentences: why THIS company needs channel loyalty. Mention their industry, scale, channel structure, and specific pain point.
Be specific to this company — not generic.
Use the EXACT pain points provided below — do not make up new ones.

{context}

Output ONLY the 3-4 sentence summary, nothing else.""")

        # ===== STEP 2: Persona Angle (Gemini call 2) =====
        print(f"  👤 Step 2/8: Persona Angle...")
        persona_type = self._detect_persona_type(designation)
        persona_text = self.data.get_persona_text(persona_type)
        persona_angle = self._call_gemini(f"""Based on the contact's designation, determine the most relevant persona angle for outreach.

Contact: {contact_name}, {designation}
Company: {company_name} ({sub_cat})
Pain Points from ICP: {pain_points}

Persona Profile:
{persona_text}

Write 2-3 sentences: which persona this contact maps to and WHY they would care about a channel loyalty platform. Reference their likely goals and pain points based on their role.

Output ONLY the 2-3 sentence persona angle, nothing else.""")

        # ===== STEP 3: Cold Email Draft (Gemini call 3) =====
        print(f"  ✉️ Step 3/8: Cold Email Draft...")
        cold_email = self._call_gemini(f"""Write a cold email for selling Xoxoday Loyalife (channel loyalty SaaS) to this contact.

{context}

ICP FIT: {icp_fit}
PERSONA ANGLE: {persona_angle}

RULES:
- Subject line: short, specific, curiosity-driven. Mention company name or industry.
- Body: UNDER 150 words
- Do NOT start with 'I hope this email finds you well' or 'My name is...'
- Open with a specific observation about their company or industry
- Reference a specific pain point FROM THE ICP DATA ABOVE — do not invent pain points
- Introduce Loyalife briefly (1-2 sentences)
- End with ONE clear CTA (e.g., '15-min call this Thursday?')
- Sign off with exactly: {self.sender_name}, {self.sender_title}
- Do NOT write [Your Name] — use the actual name provided above
- CTA must be UNIQUE — do NOT always say '15 minutes this Thursday'. Vary it: 'quick 10-min call this week?', 'worth a short chat?', 'can I send you a 2-page brief?', 'open to a 15-min demo next week?'
- Tone: Professional, direct, Indian business context
- NEVER use: 'synergy', 'leverage', 'unlock', 'game-changer'

Output format:
SUBJECT: [subject line]
BODY:
[email body]""")

        # ===== STEP 4: LinkedIn Connection Request (Gemini call 4) =====
        print(f"  🔗 Step 4/8: LinkedIn Connection Request...")
        linkedin_request = self._call_gemini(f"""Write a LinkedIn connection request for {contact_name} ({designation}) at {company_name}.

Context: You sell Xoxoday Loyalife, a channel loyalty platform. You want to connect professionally.
Their industry: {sub_cat}

RULES:
- UNDER 300 characters (LinkedIn enforces this limit)
- Mention something specific about their company or role
- NO selling — just a reason to connect
- Professional, warm tone

Output ONLY the connection request text, nothing else. No labels, no prefixes.""")

        # ===== STEP 5: LinkedIn Follow-up Draft (Gemini call 5) =====
        print(f"  🔄 Step 5/8: LinkedIn Follow-up Draft...")
        linkedin_followup = self._call_gemini(f"""Write a LinkedIn follow-up message to send AFTER {contact_name} accepts your connection request.

Company: {company_name} ({sub_cat})
Their pain points (from ICP data): {pain_points}

RULES:
- UNDER 200 characters
- Reference something specific (their industry, a case study like Wonder Cement)
- Include a soft CTA (15-min chat, share a case study)
- Friendly, not pushy

Output ONLY the follow-up message, nothing else.""")

        # ===== STEP 6: Email Follow-up Draft (Gemini call 6) =====
        print(f"  📩 Step 6/8: Email Follow-up Draft...")
        email_followup = self._call_gemini(f"""Write a follow-up email to send 5 days after the cold email if no response.

Original cold email was about: {cold_email[:200]}

Company: {company_name} ({sub_cat})
Contact: {contact_name}, {designation}
Pain points from ICP: {pain_points}

RULES:
- Subject: "Re: [original subject]" — extract from the cold email above
- Body: UNDER 100 words
- Reference your previous email briefly (do NOT repeat it)
- Add ONE new data point or insight they haven't seen
- Offer something lower-friction (case study, brief, report)
- Do NOT use 'Just following up' — BANNED
- Sign off with exactly: {self.sender_name}, {self.sender_title}
- Do NOT write [Your Name] — use the actual name provided above

Output format:
SUBJECT: Re: [extracted subject]
BODY:
[follow-up body]""")

        # ===== STEP 7: Self-Check (Gemini call 7) =====
        print(f"  ✅ Step 7/8: Self-Check...")
        all_drafts = f"""COLD EMAIL:
{cold_email}

LINKEDIN REQUEST:
{linkedin_request}

LINKEDIN FOLLOW-UP:
{linkedin_followup}

EMAIL FOLLOW-UP:
{email_followup}"""

        self_check = self._call_gemini(f"""You are a quality reviewer. Check these outreach drafts against 8 criteria.

Company: {company_name} ({sub_cat})
Contact: {contact_name}, {designation}
Pain Points from ICP Excel: {pain_points}

DRAFTS:
{all_drafts}

CHECK EACH CRITERION — answer PASS or FAIL with a brief reason:
1. SPECIFICITY: Does it mention {company_name} by name and reference their specific industry?
2. NON-GENERIC: Would this FAIL if you swapped in a different company name?
3. PAIN POINT: Does it reference a real pain point from the ICP data: {pain_points[:150]}?
4. DATA POINT: Does it include at least one number or statistic?
5. PERSONA MATCH: Does it speak to someone with the title '{designation}'?
6. CTA CLARITY: Is there exactly ONE clear call-to-action in the cold email?
7. EMAIL LENGTH: Is the cold email under 150 words?
8. LINKEDIN LENGTH: Is the LinkedIn request under 300 characters?

Output format:
1. SPECIFICITY: PASS/FAIL — reason
2. NON-GENERIC: PASS/FAIL — reason
...etc for all 8""")

        # ===== STEP 8: Improve Once (Gemini call 8) =====
        print(f"  🔧 Step 8/8: Improve Once...")
        improved = self._call_gemini(f"""You are an expert B2B outreach editor. Improve these drafts based on the self-check results.

SELF-CHECK RESULTS:
{self_check}

ORIGINAL DRAFTS:
{all_drafts}

COMPANY CONTEXT:
{context}

INSTRUCTIONS:
- Fix EVERY item that FAILED in the self-check
- If everything passed, still make the messaging sharper and more specific
- Keep all original RULES (email <150 words, LinkedIn <300 chars, no banned phrases)
- Pain points MUST come from the ICP data provided — do not invent new ones
- Make it sound like a human wrote it after 30 minutes of research
- The sender name is {self.sender_name}, {self.sender_title}. Replace any [Your Name] placeholder with this exact name.
- Vary the CTA — do not use '15 minutes this Thursday' every time


Output the IMPROVED versions in this EXACT format:
COLD_EMAIL_SUBJECT: [subject]
COLD_EMAIL_BODY: [body]
LINKEDIN_REQUEST: [text under 300 chars]
LINKEDIN_FOLLOWUP: [text under 200 chars]
EMAIL_FOLLOWUP_SUBJECT: [subject]
EMAIL_FOLLOWUP_BODY: [body]""")

        # Parse improved output
        parsed = self._parse_improved(improved, cold_email, linkedin_request, linkedin_followup, email_followup)

        # Build final output
        now = datetime.now()
        followup_days = int(os.getenv("FOLLOWUP_DAYS", 5))

        
        return {
            # Company info
            "company_name": company_name,
            "sub_category": sub_cat,
            "segment": company.get("segment", ""),
            "website": company.get("website", ""),
            "revenue": company.get("revenue", ""),
            "priority": company.get("priority", ""),
            # Contact info
            "contact_name": contact_name,
            "contact_title": designation,
            "contact_email": contact.get("email", ""),
            "contact_linkedin": contact.get("linkedin_url", ""),
            # Persona & ICP (Gemini output)
            "persona_targeted": persona_type,
            "icp_fit_summary": icp_fit,
            "persona_angle": persona_angle,
            # Pain points & channel (from ICP Excel)
            "pain_points_from_icp": pain_points,
            "channel_structure": channel_structure,
            # Cold email (Gemini output)
            "cold_email_subject": parsed["cold_email_subject"],
            "cold_email_body": parsed["cold_email_body"],
            # LinkedIn connection request (Gemini output)
            "linkedin_request": parsed["linkedin_request"],
            # LinkedIn follow-up (Gemini output)
            "linkedin_followup": parsed["linkedin_followup"],
            # Email follow-up (Gemini output)
            "email_followup_subject": parsed["email_followup_subject"],
            "email_followup_body": parsed["email_followup_body"],
            # Self-check (Gemini output)
            "self_check": self_check,
            # Status & tracking
            "cold_email_status": "pending",
            "linkedin_request_status": "not_sent",
            "channel": "Email",
            "date_generated": now.isoformat(),
            "date_sent": now.isoformat(),
            "followup_date": (now + timedelta(days=followup_days)).strftime("%Y-%m-%d"),
            "followup_email_sent": "no",
            "followup_linkedin_sent": "no",
            "response_status": "pending",
            "notes": "",
        }


    # ==========================================================
    # DATA LOOKUP METHODS — Read from ICP.xlsx, not hardcoded
    # ==========================================================

    def _get_subcategory_from_target(self, company_name: str) -> str:
        """
        Look up sub-category from ICP.xlsx → Target Companies sheet.
        Column B = Sub-Category, Column C = Company Name.
        Match company_name → return sub_category.
        """
        for company in self.data.companies:
            if company["company_name"].lower().strip() == company_name.lower().strip():
                return company.get("sub_category", "")

        # Also try partial match (e.g., "Berger Paints" matches "Berger Paints")
        for company in self.data.companies:
            if company_name.lower().strip() in company["company_name"].lower().strip() or \
               company["company_name"].lower().strip() in company_name.lower().strip():
                return company.get("sub_category", "")

        return ""

    def _get_icp_data_from_sheet(self, sub_category: str) -> dict:
        """
        Look up pain points from ICP.xlsx → ICP sheet.
        Match sub_category → return pain_points (Column J) and channel_structure.
        """
        icp = self.data.get_icp(sub_category)
        return {
            "pain_points": icp.get("pain_points", "Not available in ICP sheet"),
            "channel_structure": icp.get("channel_structure", "Not available in ICP sheet"),
        }

    # ==========================================================
    # HELPER METHODS
    # ==========================================================

    def _detect_persona_type(self, designation: str) -> str:
        """Map contact designation to persona type using keyword matching."""
        d = designation.lower()

        eu_keywords = ["regional", "zonal", "area", "territory", "state", "branch", "rsm", "asm"]
        ic_keywords = ["marketing", "trade", "brand", "channel", "cmo", "activation", "loyalty", "campaign"]

        if any(k in d for k in eu_keywords):
            return "End-User"
        elif any(k in d for k in ic_keywords):
            return "Influencer-Champion"
        else:
            return "Decision-Maker"

    def _call_gemini(self, prompt: str) -> str:
        """Single Gemini API call."""
        try:
            response = self.model.generate_content(prompt)
            return response.text.strip()
        except Exception as e:
            raise RuntimeError(f"Gemini API error: {e}")

    def _parse_improved(self, improved_text: str, orig_email: str,
                        orig_li: str, orig_li_fu: str, orig_email_fu: str) -> dict:
        """Parse the improved output from Step 8 into structured fields."""
        result = {
            "cold_email_subject": "",
            "cold_email_body": "",
            "linkedin_request": "",
            "linkedin_followup": "",
            "email_followup_subject": "",
            "email_followup_body": "",
        }

        lines = improved_text.split("\n")
        current_field = None
        current_content = []

        field_map = {
            "COLD_EMAIL_SUBJECT:": "cold_email_subject",
            "COLD_EMAIL_BODY:": "cold_email_body",
            "LINKEDIN_REQUEST:": "linkedin_request",
            "LINKEDIN_FOLLOWUP:": "linkedin_followup",
            "EMAIL_FOLLOWUP_SUBJECT:": "email_followup_subject",
            "EMAIL_FOLLOWUP_BODY:": "email_followup_body",
        }

        for line in lines:
            stripped = line.strip()
            if stripped == "---" or stripped.startswith("```"):
                continue

            matched = False
            for prefix, field_name in field_map.items():
                if stripped.upper().startswith(prefix.upper()):
                    # Save previous field
                    if current_field:
                        result[current_field] = "\n".join(current_content).strip()
                    current_field = field_name
                    after = stripped[len(prefix):].strip()
                    current_content = [after] if after else []
                    matched = True
                    break

            if not matched and current_field:
                current_content.append(stripped)

        # Save last field
        if current_field:
            result[current_field] = "\n".join(current_content).strip()

        # ===== FALLBACKS if Gemini didn't follow the format exactly =====

        # Cold email subject fallback
        if not result["cold_email_subject"]:
            for line in orig_email.split("\n"):
                if line.strip().upper().startswith("SUBJECT:"):
                    result["cold_email_subject"] = line.strip()[8:].strip()
                    break

        # Cold email body fallback
        if not result["cold_email_body"]:
            if "BODY:" in orig_email:
                result["cold_email_body"] = orig_email.split("BODY:")[-1].strip()
            else:
                result["cold_email_body"] = orig_email

        # LinkedIn request fallback
        if not result["linkedin_request"]:
            result["linkedin_request"] = orig_li[:300]  # Enforce 300 char limit

        # LinkedIn follow-up fallback
        if not result["linkedin_followup"]:
            result["linkedin_followup"] = orig_li_fu[:200]  # Enforce 200 char limit

        # Email follow-up subject fallback
        if not result["email_followup_subject"]:
            for line in orig_email_fu.split("\n"):
                if line.strip().upper().startswith("SUBJECT:"):
                    result["email_followup_subject"] = line.strip()[8:].strip()
                    break

        # Email follow-up body fallback
        if not result["email_followup_body"]:
            if "BODY:" in orig_email_fu:
                result["email_followup_body"] = orig_email_fu.split("BODY:")[-1].strip()
            else:
                result["email_followup_body"] = orig_email_fu

        return result