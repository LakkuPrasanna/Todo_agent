"""
Groq LLM integration for natural language task parsing.
This module provides functions to parse natural language input into structured task data.
"""

import os
import json
import re
from datetime import datetime, timedelta
from django.conf import settings
from groq import Groq
import logging

logger = logging.getLogger(__name__)


class TaskParser:
    """Class for parsing natural language input into task data using Groq LLM."""
    
    def __init__(self):
        self.client = None
        self.api_key = getattr(settings, 'GROQ_API_KEY', None)
        
        # Only initialize Groq if we have a valid API key
        if self.api_key and self.api_key != 'your-groq-api-key-here' and self.api_key.startswith('gsk_'):
            try:
                self.client = Groq(api_key=self.api_key)
                logger.info("Groq client initialized successfully")
            except Exception as e:
                logger.warning(f"Failed to initialize Groq client: {e}")
                self.client = None
        else:
            logger.info("Groq client not initialized - using fallback parsing")
    
    def parse_task_input(self, user_input):
        """
        Parse natural language input into structured task data.
        
        Args:
            user_input (str): Natural language description of the task
            
        Returns:
            dict: Structured task data with title, description, scheduled_time, priority
        """
        if not self.client:
            return self._fallback_parse(user_input)
        
        try:
            # Create a prompt for the LLM
            prompt = self._create_parsing_prompt(user_input)
            
            # Call Groq API
            response = self.client.chat.completions.create(
                model="llama3-8b-8192",  # Using Llama 3 model
                messages=[
                    {
                        "role": "system",
                        "content": "You are a helpful assistant that parses natural language task descriptions into structured data. Always respond with valid JSON."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.1,
                max_tokens=500
            )
            
            # Parse the response
            response_text = response.choices[0].message.content.strip()
            
            # Extract JSON from response
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                task_data = json.loads(json_match.group())
                return self._validate_and_clean_task_data(task_data)
            else:
                logger.warning("No JSON found in Groq response")
                return self._fallback_parse(user_input)
                
        except Exception as e:
            logger.error(f"Error parsing task with Groq: {e}")
            return self._fallback_parse(user_input)
    
    def _create_parsing_prompt(self, user_input):
        """Create a prompt for the LLM to parse task input."""
        return f"""
Parse the following natural language task description into structured JSON data:

Input: "{user_input}"

Extract and return a JSON object with the following fields:
- title: A clear, concise title for the task
- description: Detailed description (can be the same as input if no additional details)
- scheduled_time: ISO format datetime string (extract time from input, default to today if no time specified)
- priority: "low", "medium", or "high" (infer from urgency words like "urgent", "important", "asap")

Rules:
1. If no specific time is mentioned, assume the task should be done today
2. If no time is specified, use a reasonable default time (e.g., 2 PM)
3. Infer priority from urgency indicators in the text
4. Keep the title concise but descriptive
5. Return ONLY the JSON object, no additional text

Example output:
{{
    "title": "Buy groceries",
    "description": "Buy groceries for the week including milk, bread, and vegetables",
    "scheduled_time": "2024-01-15T14:00:00Z",
    "priority": "medium"
}}
"""
    
    def _validate_and_clean_task_data(self, task_data):
        """Validate and clean the parsed task data."""
        try:
            # Ensure required fields exist
            if 'title' not in task_data:
                task_data['title'] = "Untitled Task"
            
            if 'description' not in task_data:
                task_data['description'] = task_data['title']
            
            if 'priority' not in task_data:
                task_data['priority'] = 'medium'
            
            # Validate priority
            if task_data['priority'] not in ['low', 'medium', 'high']:
                task_data['priority'] = 'medium'
            
            # Parse and validate scheduled_time
            if 'scheduled_time' in task_data:
                try:
                    # Try to parse the datetime
                    scheduled_time = datetime.fromisoformat(task_data['scheduled_time'].replace('Z', '+00:00'))
                    
                    # If the time is in the past, move it to today
                    now = datetime.now()
                    if scheduled_time.date() < now.date():
                        scheduled_time = scheduled_time.replace(
                            year=now.year,
                            month=now.month,
                            day=now.day
                        )
                    
                    task_data['scheduled_time'] = scheduled_time.isoformat()
                    
                except Exception as e:
                    logger.warning(f"Error parsing scheduled_time: {e}")
                    # Set default time to 2 PM today
                    today = datetime.now().replace(hour=14, minute=0, second=0, microsecond=0)
                    task_data['scheduled_time'] = today.isoformat()
            else:
                # Set default time to 2 PM today
                today = datetime.now().replace(hour=14, minute=0, second=0, microsecond=0)
                task_data['scheduled_time'] = today.isoformat()
            
            return task_data
            
        except Exception as e:
            logger.error(f"Error validating task data: {e}")
            return self._fallback_parse(task_data.get('title', 'Untitled Task'))
    
    def _fallback_parse(self, user_input):
        """Fallback parsing when Groq is not available."""
        logger.info("Using fallback parsing")
        
        # Simple regex-based parsing
        title = user_input.strip()
        
        # Try to extract time information
        time_patterns = [
            r'at (\d{1,2}):(\d{2})',  # "at 2:30"
            r'at (\d{1,2})',  # "at 2"
            r'(\d{1,2}):(\d{2})',  # "2:30"
            r'(\d{1,2}) (am|pm)',  # "2 pm"
        ]
        
        scheduled_time = datetime.now().replace(hour=14, minute=0, second=0, microsecond=0)
        
        for pattern in time_patterns:
            match = re.search(pattern, user_input.lower())
            if match:
                try:
                    if ':' in match.group(0):
                        hour, minute = map(int, match.group(1), match.group(2))
                    else:
                        hour = int(match.group(1))
                        minute = 0
                    
                    # Handle AM/PM
                    if 'pm' in user_input.lower() and hour != 12:
                        hour += 12
                    elif 'am' in user_input.lower() and hour == 12:
                        hour = 0
                    
                    scheduled_time = scheduled_time.replace(hour=hour, minute=minute)
                    break
                except:
                    continue
        
        # Determine priority based on keywords
        priority = 'medium'
        urgency_words = ['urgent', 'asap', 'immediately', 'important', 'critical']
        if any(word in user_input.lower() for word in urgency_words):
            priority = 'high'
        
        return {
            'title': title,
            'description': user_input,
            'scheduled_time': scheduled_time.isoformat(),
            'priority': priority
        }
    
    def is_available(self):
        """Check if Groq service is available."""
        return self.client is not None


# Global task parser instance
task_parser = TaskParser()
