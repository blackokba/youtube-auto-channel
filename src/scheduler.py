import schedule
import time
from datetime import datetime, timedelta
from config import Config
from src.logger import Logger
import json
import os

class VideoScheduler:
    """Schedule automatic video generation and uploading"""
    
    def __init__(self, main_function):
        self.main_function = main_function
        self.is_running = False
        self.next_run = None
        self.last_run = None
        self.runs_today = 0
        self.runs_completed = 0
        self.runs_failed = 0
        self.stats_file = os.path.join(Config.DATA_DIR, "scheduler_stats.json")
        
        self.load_stats()
    
    def schedule_job(self):
        """Schedule the video generation job"""
        interval = Config.SCHEDULE_INTERVAL
        
        if interval <= 0:
            Logger.info("Scheduling disabled (SCHEDULE_INTERVAL = 0)")
            return False
        
        Logger.info(f"Scheduling video generation every {interval} hours")
        
        # Schedule the job
        schedule.every(interval).hours.do(self.run_job)
        
        # Calculate next run
        self.calculate_next_run(interval)
        
        return True
    
    def calculate_next_run(self, interval):
        """Calculate when the next job will run"""
        self.next_run = datetime.now() + timedelta(hours=interval)
        Logger.info(f"Next run scheduled for: {self.next_run.strftime('%Y-%m-%d %H:%M:%S')}")
    
    def run_job(self):
        """Execute the scheduled job"""
        try:
            Logger.info("="*60)
            Logger.info(f"SCHEDULED JOB STARTED at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            Logger.info("="*60)
            
            # Run the main function
            result = self.main_function()
            
            if result:
                self.runs_completed += 1
                Logger.success("Scheduled job completed successfully")
            else:
                self.runs_failed += 1
                Logger.error("Scheduled job failed")
            
            self.last_run = datetime.now()
            self.runs_today += 1
            
            # Save stats
            self.save_stats()
            
            # Calculate next run
            self.calculate_next_run(Config.SCHEDULE_INTERVAL)
            
            Logger.info("="*60 + "\n")
            
            return result
        
        except Exception as e:
            self.runs_failed += 1
            Logger.error(f"Error in scheduled job: {e}")
            self.save_stats()
            return False
    
    def start(self):
        """Start the scheduler"""
        if not self.schedule_job():
            return False
        
        self.is_running = True
        Logger.success("Scheduler started")
        
        try:
            Logger.info("Scheduler is running. Press Ctrl+C to stop.")
            while self.is_running:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
        
        except KeyboardInterrupt:
            Logger.info("\nScheduler stopped by user")
            self.is_running = False
        
        except Exception as e:
            Logger.error(f"Scheduler error: {e}")
            self.is_running = False
    
    def stop(self):
        """Stop the scheduler"""
        self.is_running = False
        Logger.info("Scheduler stopped")
    
    def save_stats(self):
        """Save scheduler statistics"""
        try:
            stats = {
                "last_run": self.last_run.isoformat() if self.last_run else None,
                "next_run": self.next_run.isoformat() if self.next_run else None,
                "runs_today": self.runs_today,
                "runs_completed": self.runs_completed,
                "runs_failed": self.runs_failed,
                "success_rate": f"{(self.runs_completed / max(1, self.runs_today)) * 100:.1f}%"
            }
            
            with open(self.stats_file, 'w') as f:
                json.dump(stats, f, indent=2)
        
        except Exception as e:
            Logger.warning(f"Error saving scheduler stats: {e}")
    
    def load_stats(self):
        """Load scheduler statistics from previous runs"""
        try:
            if os.path.exists(self.stats_file):
                with open(self.stats_file, 'r') as f:
                    stats = json.load(f)
                    Logger.info(f"Previous stats: {stats['runs_completed']} completed, {stats['runs_failed']} failed")
        
        except Exception as e:
            Logger.warning(f"Error loading scheduler stats: {e}")
    
    def get_status(self):
        """Get current scheduler status"""
        return {
            "is_running": self.is_running,
            "last_run": self.last_run.isoformat() if self.last_run else None,
            "next_run": self.next_run.isoformat() if self.next_run else None,
            "runs_today": self.runs_today,
            "runs_completed": self.runs_completed,
            "runs_failed": self.runs_failed,
            "success_rate": f"{(self.runs_completed / max(1, self.runs_today)) * 100:.1f}%" if self.runs_today > 0 else "N/A"
        }
    
    def display_status(self):
        """Display scheduler status"""
        status = self.get_status()
        print("\n" + "="*60)
        print("📊 SCHEDULER STATUS")
        print("="*60)
        print(f"Running: {status['is_running']}")
        print(f"Last Run: {status['last_run'] or 'Never'}")
        print(f"Next Run: {status['next_run'] or 'Not scheduled'}")
        print(f"Runs Today: {status['runs_today']}")
        print(f"Completed: {status['runs_completed']}")
        print(f"Failed: {status['runs_failed']}")
        print(f"Success Rate: {status['success_rate']}")
        print("="*60 + "\n")
