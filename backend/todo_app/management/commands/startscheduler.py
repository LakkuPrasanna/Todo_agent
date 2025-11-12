"""
Django management command to start the task scheduler.
"""

from django.core.management.base import BaseCommand
from todo_app.scheduler import start_scheduler, stop_scheduler
import signal
import sys


class Command(BaseCommand):
    help = 'Start the task scheduler for reminders and summaries'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--daemon',
            action='store_true',
            help='Run as daemon process',
        )
    
    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('Starting task scheduler...')
        )
        
        # Setup signal handlers for graceful shutdown
        def signal_handler(signum, frame):
            self.stdout.write(
                self.style.WARNING('Received shutdown signal, stopping scheduler...')
            )
            stop_scheduler()
            sys.exit(0)
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        try:
            start_scheduler()
            self.stdout.write(
                self.style.SUCCESS('Task scheduler started successfully!')
            )
            self.stdout.write('Press Ctrl+C to stop the scheduler.')
            
            # Keep the process running
            import time
            while True:
                time.sleep(1)
                
        except KeyboardInterrupt:
            self.stdout.write(
                self.style.WARNING('Received keyboard interrupt, stopping scheduler...')
            )
            stop_scheduler()
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error starting scheduler: {e}')
            )
            stop_scheduler()
            raise
