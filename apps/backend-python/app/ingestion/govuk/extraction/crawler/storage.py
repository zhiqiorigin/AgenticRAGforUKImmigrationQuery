from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path

try:
    from pymongo import MongoClient  # type: ignore[reportMissingImports]
except ImportError:
    MongoClient = None


class PageStorage:
    def __init__(self, use_mongodb: bool, output_file: Path):
        self.use_mongodb = use_mongodb
        self.output_file = output_file
        self.local_categories: dict[str, dict] = {}
        self.local_pages: dict[str, dict] = {}

        if self.use_mongodb:
            if MongoClient is None:
                raise RuntimeError("pymongo is not installed. Install it or run without --use-mongodb.")
            self.client = MongoClient("mongodb://localhost:27017/")
            self.db = self.client["ukvi"]
            self.pages = self.db["pages"]
            self.categories = self.db["categories"]
        else:
            self.client = None
            self.db = None
            self.pages = None
            self.categories = None

    def save_category(self, name: str, url: str, parent, level: int):
        if self.use_mongodb:
            existing = self.categories.find_one({"url": url})
            if existing:
                updates = {}
                if existing.get("level") != level:
                    updates["level"] = level
                if existing.get("parent_id") != parent:
                    updates["parent_id"] = parent
                if updates:
                    self.categories.update_one({"_id": existing["_id"]}, {"$set": updates})
                return existing["_id"]

            result = self.categories.insert_one(
                {
                    "name": name,
                    "url": url,
                    "parent_id": parent,
                    "level": level,
                    "created_at": datetime.utcnow(),
                }
            )
            return result.inserted_id

        existing = self.local_categories.get(url)
        if existing:
            return existing["_id"]

        category_id = len(self.local_categories) + 1
        self.local_categories[url] = {
            "_id": category_id,
            "name": name,
            "url": url,
            "parent_id": parent,
            "level": level,
            "created_at": datetime.utcnow().isoformat(),
        }
        return category_id

    def save_guidance_or_rules_page(self, title: str, url: str, content_html: str, page_type: str, category_id):
        content_hash = hashlib.md5(content_html.encode()).hexdigest()

        if self.use_mongodb:
            existing = self.pages.find_one({"url": url})
            if existing:
                if existing.get("content_hash") != content_hash:
                    self.pages.update_one(
                        {"url": url},
                        {
                            "$set": {
                                "title": title,
                                "content": content_html,
                                "content_hash": content_hash,
                                "type": page_type,
                                "category_id": category_id,
                                "updated_at": datetime.utcnow(),
                            }
                        },
                    )
            else:
                self.pages.insert_one(
                    {
                        "title": title,
                        "url": url,
                        "content": content_html,
                        "content_hash": content_hash,
                        "type": page_type,
                        "category_id": category_id,
                        "created_at": datetime.utcnow(),
                        "updated_at": datetime.utcnow(),
                    }
                )
            return

        existing = self.local_pages.get(url)
        if (not existing) or existing.get("content_hash") != content_hash:
            now = datetime.utcnow().isoformat()
            created_at = existing.get("created_at") if existing else now
            self.local_pages[url] = {
                "title": title,
                "url": url,
                "content": content_html,
                "content_hash": content_hash,
                "type": page_type,
                "category_id": category_id,
                "created_at": created_at,
                "updated_at": now,
            }

    def write_local_output(self) -> tuple[Path, Path]:
        output_path = self.output_file
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with output_path.open("w", encoding="utf-8") as file:
            for item in self.local_pages.values():
                file.write(json.dumps(item, ensure_ascii=False) + "\n")

        categories_path = output_path.with_name(output_path.stem + "_categories.jsonl")
        with categories_path.open("w", encoding="utf-8") as file:
            for item in self.local_categories.values():
                file.write(json.dumps(item, ensure_ascii=False) + "\n")

        return output_path, categories_path

