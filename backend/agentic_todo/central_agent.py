import re
import logging
from typing import Dict, Any

from .reader_agent import ReaderAgent
from .storage_agent import StorageAgent
from .scheduler_agent import SchedulerAgent
from .summarizer_agent import SummarizerAgent

# Configure logging for central agent
logger = logging.getLogger('central_agent')
logger.setLevel(logging.INFO)
handler = logging.StreamHandler()
formatter = logging.Formatter('%(asctime)s - CENTRAL - %(levelname)s - %(message)s')
handler.setFormatter(formatter)
logger.addHandler(handler)


class CentralAgent:
    def __init__(self, mongo_client, db_name: str):
        self.reader = ReaderAgent()
        self.storage = StorageAgent(mongo_client, db_name)
        self.scheduler = SchedulerAgent(mongo_client, db_name)
        self.summarizer = SummarizerAgent(mongo_client, db_name)

    def route(self, message: str) -> Dict[str, Any]:
        text = message.strip()
        logger.info(f"🎯 CENTRAL AGENT received message: '{text}'")
        
        # Rule-based intent detection
        if re.search(r"\b(summary|summarize|report)\b", text, re.I):
            logger.info(f"📊 Intent detected: SUMMARIZE - delegating to Summarizer Agent")
            summary = self.summarizer.generate_summary()
            logger.info(f"✅ Summary generated successfully")
            return {"intent": "summarize", "data": summary}

        # Default flow: read -> store -> schedule
        logger.info(f"🔄 Intent detected: CREATE_TASK - starting task creation flow")
        logger.info(f"📖 Step 1: Delegating to Reader Agent")
        task = self.reader.parse_text_to_task(text)
        logger.info(f"✅ Reader Agent completed - extracted task: {task.get('title', 'Untitled')}")
        
        logger.info(f"💾 Step 2: Delegating to Storage Agent")
        stored = self.storage.save_task(task)
        logger.info(f"✅ Storage Agent completed - task saved with ID: {stored.get('_id')}")
        
        logger.info(f"⏰ Step 3: Delegating to Scheduler Agent")
        self.scheduler.ensure_job_for_task(stored)
        logger.info(f"✅ Scheduler Agent completed - reminders scheduled")
        
        logger.info(f"🎉 Task creation flow completed successfully!")
        return {"intent": "create_task", "data": stored}


