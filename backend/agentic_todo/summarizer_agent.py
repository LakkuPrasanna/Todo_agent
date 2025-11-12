from datetime import datetime
import logging

# Configure logging for summarizer agent
logger = logging.getLogger('summarizer_agent')
logger.setLevel(logging.INFO)
handler = logging.StreamHandler()
formatter = logging.Formatter('%(asctime)s - SUMMARIZER - %(levelname)s - %(message)s')
handler.setFormatter(formatter)
logger.addHandler(handler)


class SummarizerAgent:
    def __init__(self, mongo_client, db_name: str):
        self.db = mongo_client[db_name]
        self.tasks = self.db["tasks"]
        self.summaries = self.db["summaries"]

    def generate_summary(self):
        logger.info(f"📊 SUMMARIZER AGENT generating summary")
        
        total = self.tasks.count_documents({})
        completed = self.tasks.count_documents({"status": "completed"})
        pending = total - completed
        
        logger.info(f"📈 Task statistics - Total: {total}, Completed: {completed}, Pending: {pending}")
        
        latest_tasks = []
        for t in self.tasks.find().sort("updated_at", -1).limit(5):
            t["_id"] = str(t["_id"]) 
            latest_tasks.append({
                "id": t["_id"],
                "title": t.get("title", ""),
                "status": t.get("status", "pending"),
                "scheduled_for": t.get("scheduled_for"),
            })

        summary = {
            "created_at": datetime.utcnow().isoformat(),
            "total": total,
            "completed": completed,
            "pending": pending,
            "latest": latest_tasks,
        }
        
        logger.info(f"💾 Saving summary to database: {summary}")
        self.summaries.insert_one(summary)
        logger.info(f"✅ SUMMARIZER AGENT completed - summary generated and saved")
        return summary


