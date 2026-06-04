"""
Data Loader — Reads ICP.xlsx, User_Personas.xlsx, Product_Context.docx, ICP-Contacts.xlsx
"""

import pandas as pd
from docx import Document
import os


class DataLoader:
    def __init__(self, data_dir="./data"):
        self.data_dir = data_dir
        self.contacts = []
        self.companies = []        # From Target Companies sheet
        self.companies_detail = [] # From Companies_Filtered sheet (has revenue, employees)
        self.icp_definitions = []  # From ICP sheet (pain points, channel structure)
        self.personas = {}
        self.product_context = ""
        self._load_all()

    def _load_all(self):
        print("\n📂 Loading data...")
        self._load_contacts()
        self._load_icp()
        self._load_personas()
        self._load_product_context()
        print(f"✅ Loaded: {len(self.contacts)} contacts, {len(self.companies)} companies, {len(self.icp_definitions)} ICP sub-categories\n")

    # ---------- CONTACTS ----------
    def _load_contacts(self):
        for name in ["ICP-Contacts.xlsx", "ICP_Contacts.xlsx"]:
            path = os.path.join(self.data_dir, name)
            if os.path.exists(path):
                df = pd.read_excel(path, sheet_name="Contacts", engine="openpyxl")
                print(f"  📋 Contacts file columns: {list(df.columns)}")
                for _, row in df.iterrows():
                    self.contacts.append({
                        "company_name": str(row.get("Company Name", "")).strip(),
                        "contact_name": str(row.get("Contact Name", "")).strip(),
                        "designation": str(row.get("Designation", "")).strip(),
                        "linkedin_url": str(row.get("LinkedIn Profile URL", "")).strip(),
                        "email": str(row.get("Email", "")).strip() if "Email" in df.columns else "",
                    })
                print(f"  📋 Contacts: {len(self.contacts)} loaded from {name}")
                return
        print("  ⚠️ No contacts file found")

    # ---------- ICP ----------
    def _load_icp(self):
        path = os.path.join(self.data_dir, "ICP.xlsx")
        if not os.path.exists(path):
            print("  ⚠️ ICP.xlsx not found")
            return

        # ===== SHEET: Target Companies (Column B=Sub-Category, C=Company Name) =====
        try:
            # Read with headers
            df = pd.read_excel(path, sheet_name="Target Companies", engine="openpyxl")
            print(f"  🎯 Target Companies columns: {list(df.columns)}")

            for _, row in df.iterrows():
                # Get all values as strings
                vals = {col: str(row[col]).strip() if pd.notna(row[col]) else "" for col in df.columns}

                # Find the right columns by name (flexible matching)
                company_name = ""
                sub_category = ""
                segment = ""
                website = ""
                priority = ""

                for col in df.columns:
                    col_lower = str(col).lower().strip()
                    val = str(row[col]).strip() if pd.notna(row[col]) else ""

                    if "company" in col_lower and "name" in col_lower:
                        company_name = val
                    elif "sub" in col_lower and "categ" in col_lower:
                        sub_category = val
                    elif "segment" in col_lower:
                        segment = val
                    elif "website" in col_lower:
                        website = val
                    elif "priority" in col_lower:
                        priority = val

                if company_name and company_name not in ["Total", "Min", "Max", "nan", ""]:
                    self.companies.append({
                        "company_name": company_name,
                        "sub_category": sub_category,
                        "segment": segment,
                        "website": website,
                        "priority": priority,
                        "revenue": "",
                        "employees": "",
                    })

            print(f"  🎯 Target Companies: {len(self.companies)} loaded")

            # Print first 3 for verification
            for c in self.companies[:3]:
                print(f"      ✓ {c['company_name']} → {c['sub_category']} → {c['priority']}")

        except Exception as e:
            print(f"  ⚠️ Target Companies sheet error: {e}")

        # ===== SHEET: Companies_Filtered (has revenue, employees) =====
        try:
            df = pd.read_excel(path, sheet_name="Companies_Filtered", engine="openpyxl")
            print(f"  🏢 Companies_Filtered columns: {list(df.columns)}")

            for _, row in df.iterrows():
                company_name = ""
                revenue = ""
                employees = ""

                for col in df.columns:
                    col_lower = str(col).lower().strip()
                    val = str(row[col]).strip() if pd.notna(row[col]) else ""

                    if "company" in col_lower and "name" in col_lower:
                        company_name = val
                    elif "revenue" in col_lower:
                        revenue = val
                    elif "employee" in col_lower:
                        employees = val

                if company_name and company_name not in ["Total", "Min", "Max", "nan", ""]:
                    self.companies_detail.append({
                        "company_name": company_name,
                        "revenue": revenue,
                        "employees": employees,
                    })

            # Merge revenue/employees into self.companies
            for company in self.companies:
                detail = next((d for d in self.companies_detail
                              if d["company_name"].lower() == company["company_name"].lower()), None)
                if detail:
                    company["revenue"] = detail["revenue"]
                    company["employees"] = detail["employees"]

            print(f"  🏢 Companies_Filtered: {len(self.companies_detail)} loaded, merged into target companies")

        except Exception as e:
            print(f"  ⚠️ Companies_Filtered sheet error: {e}")

        # ===== SHEET: ICP (pain points in last columns, channel structure) =====
        try:
            df = pd.read_excel(path, sheet_name="ICP", engine="openpyxl")
            print(f"  📊 ICP sheet columns: {list(df.columns)}")

            # The ICP sheet has: Industry, Sub-Category, ..., Channel structure, Existing pain points
            # Column names might vary, so find them by keyword
            sub_cat_col = None
            channel_col = None
            pain_col = None

            for col in df.columns:
                col_lower = str(col).lower().strip()
                if "sub" in col_lower and "categ" in col_lower:
                    sub_cat_col = col
                elif "channel" in col_lower:
                    channel_col = col
                elif "pain" in col_lower:
                    pain_col = col

            # If column names not found, try by position (last 2 columns are usually channel + pain)
            if not sub_cat_col:
                sub_cat_col = df.columns[1] if len(df.columns) > 1 else df.columns[0]
            if not channel_col:
                channel_col = df.columns[-2] if len(df.columns) > 2 else None
            if not pain_col:
                pain_col = df.columns[-1] if len(df.columns) > 1 else None

            print(f"      Sub-Category col: {sub_cat_col}")
            print(f"      Channel col: {channel_col}")
            print(f"      Pain Points col: {pain_col}")

            for _, row in df.iterrows():
                sub_cat = str(row[sub_cat_col]).strip() if pd.notna(row.get(sub_cat_col)) else ""
                channel = str(row[channel_col]).strip() if channel_col and pd.notna(row.get(channel_col)) else ""
                pains = str(row[pain_col]).strip() if pain_col and pd.notna(row.get(pain_col)) else ""

                # Skip header/segment rows
                if not sub_cat or sub_cat in ["nan", "", "Total"] or "Segment" in sub_cat:
                    continue

                # Skip rows where sub_cat looks like an industry name (not a sub-category)
                # Sub-categories are like "Paints & Coatings", "Cement", etc.
                if channel and pains and len(pains) > 10:
                    self.icp_definitions.append({
                        "sub_category": sub_cat,
                        "channel_structure": channel,
                        "pain_points": pains,
                    })

            print(f"  📊 ICP definitions: {len(self.icp_definitions)} sub-categories loaded")

            # Print first 3 for verification
            for icp in self.icp_definitions[:3]:
                print(f"      ✓ {icp['sub_category']} → pains: {icp['pain_points'][:60]}...")

        except Exception as e:
            print(f"  ⚠️ ICP sheet error: {e}")

    # ---------- PERSONAS ----------
    def _load_personas(self):
        path = os.path.join(self.data_dir, "User_Personas.xlsx")
        if not os.path.exists(path):
            print("  ⚠️ User_Personas.xlsx not found, using built-in")
            self._builtin_personas()
            return

        for sheet in ["Decision-Maker", "Influencer-Champion", "End-User"]:
            try:
                df = pd.read_excel(path, sheet_name=sheet, engine="openpyxl")
                text_parts = []
                for _, row in df.iterrows():
                    attr = str(row.iloc[0]).strip() if pd.notna(row.iloc[0]) else ""
                    detail = str(row.iloc[1]).strip() if len(row) > 1 and pd.notna(row.iloc[1]) else ""
                    if attr and detail and detail != "nan":
                        text_parts.append(f"{attr}: {detail}")
                self.personas[sheet] = "\n".join(text_parts)
            except Exception as e:
                print(f"  ⚠️ Persona sheet '{sheet}' error: {e}")

        if not self.personas:
            self._builtin_personas()
        print(f"  👤 Personas: {len(self.personas)} loaded")

    def _builtin_personas(self):
        self.personas = {
            "Decision-Maker": "VP Sales / National Sales Head. Cares about revenue, dealer churn (15-25%), incentive ROI. Frustrated by siloed data, rising costs. Triggered by competitor loyalty programs, board mandate.",
            "Influencer-Champion": "Trade Marketing Manager. Cares about scheme participation, claims processing, BTL ROI. Frustrated by manual WhatsApp claims, 30-45 day delays, no segmentation. Triggered by failed scheme ROI, CEO mandate.",
            "End-User": "Regional Sales Manager / ASM. Cares about monthly targets, dealer satisfaction. Frustrated by 40-50% time on non-selling (MIS, claims), no dashboard. Triggered by lost dealer, missed target.",
        }

    # ---------- PRODUCT CONTEXT ----------
    def _load_product_context(self):
        for name in ["Product_Context.docx", "Product_Context_Xoxoday.docx", "Product Context.docx"]:
            path = os.path.join(self.data_dir, name)
            if os.path.exists(path):
                doc = Document(path)
                self.product_context = "\n".join([p.text for p in doc.paragraphs if p.text.strip()])
                print(f"  📄 Product context: loaded from {name}")
                return
        self.product_context = "Xoxoday Loyalife is India's first AI-powered channel incentives digitization platform. Automates scheme design, rollout, computation, gamification, WhatsApp notifications, 10M+ reward catalog, TDS 194R compliance. Replaces Excel tracking, manual claims, paper loyalty. Proof: Wonder Cement, Atomberg, Nestle, Mercedes-Benz. 250+ integrations. Live in 4 weeks. $121.5M funded."
        print("  📄 Product context: using built-in")

    # ---------- QUERY METHODS ----------
    def get_company(self, company_name):
        """Get company from Target Companies list."""
        for c in self.companies:
            if c["company_name"].lower().strip() == company_name.lower().strip():
                return c
        # Try partial match
        for c in self.companies:
            if company_name.lower().strip() in c["company_name"].lower().strip():
                return c
        return {
            "company_name": company_name,
            "sub_category": "",
            "revenue": "",
            "employees": "",
            "website": "",
            "priority": "Medium",
            "segment": "",
        }

    def get_icp(self, sub_category):
        """Get ICP definition (pain points, channel structure) for a sub-category."""
        for icp in self.icp_definitions:
            if icp["sub_category"].lower().strip() == sub_category.lower().strip():
                return icp
        # Try partial match
        for icp in self.icp_definitions:
            if sub_category.lower().strip() in icp["sub_category"].lower().strip():
                return icp
        return {
            "sub_category": sub_category,
            "channel_structure": "Not available",
            "pain_points": "Not available",
        }

    def get_persona_text(self, persona_type):
        return self.personas.get(persona_type, "Persona data not available")