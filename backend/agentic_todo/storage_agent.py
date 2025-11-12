from typing import Dict, Any
from datetime import datetime
from bson import ObjectId
import logging

# Configure logging for storage agent
logger = logging.getLogger('storage_agent')
logger.setLevel(logging.INFO)
handler = logging.StreamHandler()
formatter = logging.Formatter('%(asctime)s - STORAGE - %(levelname)s - %(message)s')
handler.setFormatter(formatter)
logger.addHandler(handler)


class StorageAgent:
    def __init__(self, mongo_client, db_name: str):
        self.db = mongo_client[db_name]
        self.tasks = self.db["tasks"]
        self.summaries = self.db["summaries"]

    def save_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        logger.info(f"💾 STORAGE AGENT saving task: '{task.get('title', 'Untitled')}'")
        logger.info(f"📊 Task data: {task}")
        
        task_document = {**task, "updated_at": datetime.utcnow().isoformat()}
        result = self.tasks.insert_one(task_document)
        task_document["_id"] = str(result.inserted_id)
        
        logger.info(f"✅ STORAGE AGENT completed - task saved with ID: {task_document['_id']}")
        logger.info(f"📝 Saved task document: {task_document}")
        return task_document

    def update_task_status(self, task_id: str, status: str) -> Dict[str, Any]:
        logger.info(f"🔄 STORAGE AGENT updating task {task_id} to status: {status}")
        self.tasks.update_one({"_id": ObjectId(task_id)}, {"$set": {"status": status, "updated_at": datetime.utcnow().isoformat()}})
        doc = self.tasks.find_one({"_id": ObjectId(task_id)})
        if doc:
            doc["_id"] = str(doc["_id"]) 
            logger.info(f"✅ STORAGE AGENT completed - task updated: {doc}")
        else:
            logger.warning(f"⚠️  Task {task_id} not found for update")
        return doc or {}

    def list_tasks(self):
        items = []
        for t in self.tasks.find().sort("scheduled_for", 1):
            t["_id"] = str(t["_id"]) 
            items.append(t)
        return items

    def save_summary(self, summary: Dict[str, Any]):
        result = self.summaries.insert_one(summary)
        return str(result.inserted_id)

    def get_latest_summary(self):
        doc = self.summaries.find_one(sort=[("created_at", -1)])
        if not doc:
            return {}
        doc["_id"] = str(doc["_id"]) 
        return doc


