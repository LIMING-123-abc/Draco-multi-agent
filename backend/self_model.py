"""
Self-model — persistent store for skills, lessons, and gaps.
Keeps last 50 lessons. JSON file-based for simplicity.
"""
import json
import os
from datetime import datetime


class SelfModel:
    def __init__(self, filepath=None):
        if filepath is None:
            filepath = os.path.join(os.path.dirname(os.path.abspath(__file__)), "self_model.json")
        self.filepath = filepath
        self.data = self._load()

    def _load(self):
        if not os.path.exists(self.filepath):
            return {"skills": {}, "preferences": {}, "lessons": [], "gaps": []}
        try:
            with open(self.filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return {"skills": {}, "preferences": {}, "lessons": [], "gaps": []}

    def _save(self):
        with open(self.filepath, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

    def record_skill_use(self, skill_name, success):
        if skill_name not in self.data["skills"]:
            self.data["skills"][skill_name] = {"success": 0, "fail": 0, "last_used": None}
        entry = self.data["skills"][skill_name]
        if success:
            entry["success"] += 1
        else:
            entry["fail"] += 1
        entry["last_used"] = datetime.now().isoformat()
        self._save()

    def add_lesson(self, task, lesson):
        self.data["lessons"].append({
            "task": task,
            "lesson": lesson,
            "timestamp": datetime.now().isoformat()
        })
        if len(self.data["lessons"]) > 50:
            self.data["lessons"] = self.data["lessons"][-50:]
        self._save()

    def suggest_gap(self, description):
        if description not in self.data["gaps"]:
            self.data["gaps"].append(description)
            self._save()

    def get_self_summary(self) -> str:
        skills = list(self.data.get("skills", {}).keys())
        gaps = self.data.get("gaps", [])
        parts = []
        if skills:
            parts.append(f"I have skills: {', '.join(skills)}.")
        if gaps:
            parts.append(f"My gaps: {', '.join(gaps)}.")
        return " ".join(parts) if parts else "No self-model data yet."
