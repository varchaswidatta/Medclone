"""
Clinical Knowledge Base Service
Handles pathology lookups, etiology reasoning, pathogen categorization,
and anatomical localization for diagnostic classes.
"""

import json
import os

KB_FILE = os.path.join(os.path.dirname(__file__), "kb_data.json")


class ClinicalKnowledgeService:
    def __init__(self, kb_path=KB_FILE):
        self.kb_path = kb_path
        self._load_knowledge_base()

    def _load_knowledge_base(self):
        with open(self.kb_path, "r", encoding="utf-8") as f:
            self.data = json.load(f)

    def lookup(self, class_id: int, species: str = "human"):
        """
        Retrieves detailed clinical profile for a predicted class ID and species.
        """
        domain = "veterinary" if species.lower() in ("veterinary", "animal", "vet") else "human"
        domain_kb = self.data.get(domain, self.data["human"])

        key = str(class_id)
        if key in domain_kb:
            return domain_kb[key]

        # Fallback to class 0 (Normal / Unremarkable)
        fallback = domain_kb.get("0", {
            "class_id": class_id,
            "diagnosis_name": f"Unclassified Condition (Class {class_id})",
            "anatomical_region": "Unspecified",
            "severity_grade": "Undetermined",
            "typical_causes": ["Etiology pending clinical review"],
            "common_pathogens": {"bacterial": [], "viral": [], "fungal": []},
            "recommended_followups": ["Specialist clinical evaluation recommended"]
        })
        return fallback

    def get_all_classes(self, species: str = "human"):
        domain = "veterinary" if species.lower() in ("veterinary", "animal", "vet") else "human"
        return list(self.data.get(domain, {}).values())
