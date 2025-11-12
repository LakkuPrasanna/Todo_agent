import re
import logging
from datetime import datetime, timedelta
from typing import Dict, Any

# Configure logging for reader agent
logger = logging.getLogger('reader_agent')
logger.setLevel(logging.INFO)
handler = logging.StreamHandler()
formatter = logging.Formatter('%(asctime)s - READER - %(levelname)s - %(message)s')
handler.setFormatter(formatter)
logger.addHandler(handler)


class ReaderAgent:
    def parse_text_to_task(self, text: str) -> Dict[str, Any]:
        logger.info(f"📖 READER AGENT parsing text: '{text}'")
        
        # Very simple parsing using regex; can be enhanced with spaCy
        title = text.strip()
        description = text.strip()
        logger.info(f"📝 Extracted title: '{title}'")

        # Time patterns: e.g., 8:30 PM, 20:30, 1:45AM, today, tomorrow
        # Also handle datetime format: 2025-10-14 06:57
        time_match = re.search(r"(\b\d{1,2}:\d{2}\s*(AM|PM)\b|\b\d{1,2}:\d{2}\b)", text, re.I)
        date_match = re.search(r"\b(\d{4}-\d{2}-\d{2}|today|tomorrow)\b", text, re.I)
        
        # Check for full datetime format: 2025-10-14 06:57
        datetime_match = re.search(r"(\d{4}-\d{2}-\d{2}\s+\d{1,2}:\d{2})", text)
        
        # Check for "tomorrow" in the text (case insensitive)
        is_tomorrow = re.search(r"\btomorrow\b", text, re.I)

        now = datetime.now()
        logger.info(f"🕐 Current time: {now}")
        
        # Handle full datetime format first (e.g., "2025-10-14 06:57")
        if datetime_match:
            datetime_str = datetime_match.group(1)
            logger.info(f"📅 Full datetime pattern found: '{datetime_str}'")
            try:
                scheduled_for = datetime.strptime(datetime_str, '%Y-%m-%d %H:%M')
                logger.info(f"✅ Parsed full datetime: {scheduled_for}")
                logger.info(f"✅ Using selected time: {scheduled_for.strftime('%Y-%m-%d %H:%M')}")
            except Exception as e:
                logger.warning(f"⚠️  Full datetime parsing failed: {e}, falling back to individual parsing")
                scheduled_for = None
        else:
            logger.info(f"📅 No full datetime pattern found in: '{text}'")
            scheduled_for = None
        
        # If full datetime parsing failed or wasn't found, try individual date/time parsing
        if scheduled_for is None:
            if date_match:
                date_token = date_match.group(1).lower()
                logger.info(f"📅 Date pattern found: '{date_token}'")
                if date_token == 'today':
                    base_date = now.date()
                elif date_token == 'tomorrow':
                    base_date = (now + timedelta(days=1)).date()
                else:
                    base_date = datetime.strptime(date_token, '%Y-%m-%d').date()
            elif is_tomorrow:
                base_date = (now + timedelta(days=1)).date()
                logger.info(f"📅 'Tomorrow' detected, using: {base_date}")
            else:
                base_date = now.date()
                logger.info(f"📅 No date pattern found, using today: {base_date}")

            if time_match:
                tm = time_match.group(1)
                logger.info(f"⏰ Time pattern found: '{tm}'")
                try:
                    if re.search(r'am|pm', tm, re.I):
                        task_time = datetime.strptime(tm.upper(), '%I:%M %p').time()
                    else:
                        task_time = datetime.strptime(tm, '%H:%M').time()
                    logger.info(f"✅ Parsed time: {task_time}")
                except Exception as e:
                    logger.warning(f"⚠️  Time parsing failed: {e}, using default")
                    task_time = (now + timedelta(minutes=1)).time()
            else:
                task_time = (now + timedelta(minutes=1)).time()
                logger.info(f"⏰ No time pattern found, using default: {task_time}")
                logger.warning(f"⚠️  Original text was: '{text}'")

            scheduled_for = datetime.combine(base_date, task_time)
        
        # Final check: if scheduled time is in the past, adjust it
        if scheduled_for < now:
            original_time = scheduled_for
            scheduled_for = now + timedelta(minutes=1)
            logger.warning(f"⚠️  Scheduled time in past ({original_time}), adjusted to: {scheduled_for}")
        else:
            logger.info(f"✅ Final scheduled time: {scheduled_for.strftime('%Y-%m-%d %H:%M:%S')}")

        task_data = {
            "title": title,
            "description": description,
            "scheduled_for": scheduled_for.isoformat(),
            "scheduled_time": scheduled_for.isoformat(),  # Add both for compatibility
            "status": "pending",
            "created_at": now.isoformat(),
        }
        
        logger.info(f"✅ READER AGENT completed - structured task: {task_data}")
        return task_data


