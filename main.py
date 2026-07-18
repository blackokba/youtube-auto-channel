#!/usr/bin/env python3
import os
import json
import random
import argparse
import sys
from config import Config
from src.logger import Logger
from src.generator import VideoGenerator
from src.uploader import YouTubeUploader
from src.scheduler import VideoScheduler
from src.notifications import NotificationManager
from src.gemini_integration import GeminiStoryGenerator

# Initialize config
Config.create_directories()


def load_topics():
    """Load topics from file"""
    try:
        with open("topics.txt", "r", encoding="utf-8") as f:
            topics = [line.strip() for line in f if line.strip()]
        Logger.success(f"Loaded {len(topics)} topics")
        return topics
    except Exception as e:
        Logger.error(f"Error loading topics: {e}")
        return ["Unknown Topic"]


def get_next_topic():
    """Get next topic, avoiding duplicates"""
    all_topics = load_topics()
    used_topics = []
    
    if os.path.exists(Config.USED_TOPICS_FILE):
        try:
            with open(Config.USED_TOPICS_FILE, "r", encoding="utf-8") as f:
                used_topics = json.load(f)
        except:
            pass
    
    available = [t for t in all_topics if t not in used_topics]
    if not available:
        used_topics = []
        available = all_topics
    
    chosen = random.choice(available)
    used_topics.append(chosen)
    
    with open(Config.USED_TOPICS_FILE, "w", encoding="utf-8") as f:
        json.dump(used_topics, f, ensure_ascii=False, indent=2)
    
    return chosen


def generate_and_upload_video(topic=None):
    """Main function to generate and upload a video"""
    try:
        Logger.info("="*60)
        Logger.info("🎬 Starting Video Generation")
        Logger.info("="*60)
        
        # Select topic
        if not topic:
            topic = get_next_topic()
        
        Logger.info(f"Topic: {topic}")
        
        # Generate video
        generator = VideoGenerator()
        video_data = generator.generate_video(topic)
        
        if not video_data:
            Logger.error("Video generation failed")
            NotificationManager.notify_error("Video Generation", "Failed to generate video", topic)
            return False
        
        Logger.success("Video generated successfully")
        NotificationManager.notify_video_generated(topic, Config.VIDEO_DURATION)
        
        # Upload video
        if Config.AUTO_UPLOAD:
            uploader = YouTubeUploader()
            video_id = uploader.upload_video(
                video_path=video_data["video_path"],
                title=video_data.get("title", topic),
                description=video_data.get("description", "")
            )
            
            if video_id:
                Logger.success(f"Video uploaded: https://youtube.com/shorts/{video_id}")
                NotificationManager.notify_video_uploaded(video_id, video_data.get("title", topic), topic)
                return True
            else:
                Logger.error("Video upload failed")
                NotificationManager.notify_error("Video Upload", "Failed to upload video", topic)
                return False
        else:
            Logger.info("Auto-upload disabled")
            return True
    
    except Exception as e:
        Logger.error(f"Error in generation process: {e}")
        NotificationManager.notify_error("Processing", str(e), topic if topic else "Unknown")
        return False


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description="YouTube Automated Channel")
    parser.add_argument("--schedule", action="store_true", help="Run in scheduling mode")
    parser.add_argument("--once", action="store_true", help="Generate one video and exit")
    parser.add_argument("--topic", type=str, help="Specific topic to generate video for")
    parser.add_argument("--stats", action="store_true", help="Show channel statistics")
    parser.add_argument("--config", action="store_true", help="Show current configuration")
    parser.add_argument("--test", action="store_true", help="Test API connections")
    parser.add_argument("--list-topics", action="store_true", help="List all available topics")
    
    args = parser.parse_args()
    
    # Display configuration if requested
    if args.config:
        Config.display_config()
        return
    
    # List topics if requested
    if args.list_topics:
        topics = load_topics()
        Logger.info("Available topics:")
        for i, topic in enumerate(topics, 1):
            print(f"{i}. {topic}")
        return
    
    # Validate configuration
    if not Config.validate():
        Logger.critical("Please configure API keys in .env file")
        return
    
    # Test connections if requested
    if args.test:
        Logger.info("Testing API connections...")
        uploader = YouTubeUploader()
        try:
            service = uploader.get_authenticated_service()
            Logger.success("✅ YouTube API connected")
        except:
            Logger.error("❌ YouTube API failed")
        
        if Config.GEMINI_API_KEY:
            try:
                gemini = GeminiStoryGenerator()
                Logger.success("✅ Gemini API connected")
            except:
                Logger.error("❌ Gemini API failed")
        
        if Config.PEXELS_API_KEY:
            Logger.success("✅ Pexels API configured")
        else:
            Logger.warning("⚠️ Pexels API not configured")
        
        return
    
    # Show channel stats if requested
    if args.stats:
        uploader = YouTubeUploader()
        stats = uploader.get_channel_stats()
        if stats:
            Logger.info("Channel Statistics:")
            print(f"  Views: {stats['views']}")
            print(f"  Subscribers: {stats['subscribers']}")
            print(f"  Videos: {stats['videos']}")
        else:
            Logger.error("Failed to retrieve channel statistics")
        return
    
    # Generate one video
    if args.once or args.topic:
        Logger.info(f"Configuration: {Config.LANGUAGE}, {Config.VIDEO_QUALITY} quality")
        if args.topic:
            success = generate_and_upload_video(args.topic)
        else:
            success = generate_and_upload_video()
        
        if success:
            Logger.success("✅ Process completed successfully")
        else:
            Logger.error("❌ Process failed")
        return
    
    # Scheduling mode
    if args.schedule:
        if Config.SCHEDULE_INTERVAL <= 0:
            Logger.error("Scheduling disabled (SCHEDULE_INTERVAL must be > 0)")
            return
        
        Config.display_config()
        scheduler = VideoScheduler(generate_and_upload_video)
        scheduler.start()
        return
    
    # Default: generate one video if no arguments
    Logger.info(f"Configuration: {Config.LANGUAGE}, {Config.VIDEO_QUALITY} quality")
    generate_and_upload_video()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        Logger.info("\nProcess interrupted by user")
        sys.exit(0)
    except Exception as e:
        Logger.critical(f"Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
