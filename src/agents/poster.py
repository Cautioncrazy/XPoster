import tweepy
import os
import json
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

class Poster:
    def __init__(self):
        self.usage_file = "config/usage.json"
        self._load_usage()

        # Ensure we don't crash on import if keys are missing
        consumer_key = os.getenv("TWITTER_CONSUMER_KEY", "dummy")
        consumer_secret = os.getenv("TWITTER_CONSUMER_SECRET", "dummy")
        access_token = os.getenv("TWITTER_ACCESS_TOKEN", "dummy")
        access_token_secret = os.getenv("TWITTER_ACCESS_TOKEN_SECRET", "dummy")

        # v1.1 API for media upload
        auth = tweepy.OAuth1UserHandler(
            consumer_key,
            consumer_secret,
            access_token,
            access_token_secret,
        )
        self.api_v1 = tweepy.API(auth)

        # v2 API for tweeting
        self.client = tweepy.Client(
            consumer_key=consumer_key,
            consumer_secret=consumer_secret,
            access_token=access_token,
            access_token_secret=access_token_secret,
        )

    def _load_usage(self):
        current_month = datetime.now().strftime("%Y-%m")
        if os.path.exists(self.usage_file):
            try:
                with open(self.usage_file, 'r') as f:
                    self.usage = json.load(f)
                    if self.usage.get("month") != current_month:
                        self.usage = {"monthly_count": 0, "month": current_month}
            except:
                self.usage = {"monthly_count": 0, "month": current_month}
        else:
            self.usage = {"monthly_count": 0, "month": current_month}

    def _save_usage(self):
        # Ensure config dir exists
        os.makedirs(os.path.dirname(self.usage_file), exist_ok=True)
        with open(self.usage_file, 'w') as f:
            json.dump(self.usage, f)

    def post_text(self, text, reply_to_tweet_id=None):
        if self.usage["monthly_count"] >= 1500:
            return False, "Monthly API limit reached (1500 posts)."

        try:
            if reply_to_tweet_id:
                response = self.client.create_tweet(text=text, in_reply_to_tweet_id=reply_to_tweet_id)
            else:
                response = self.client.create_tweet(text=text)

            self.usage["monthly_count"] += 1
            self._save_usage()
            return True, f"Successfully posted: {response.data['id']}"
        except Exception as e:
            return False, f"Failed to post text: {str(e)}"

    def post_image(self, image_path, text):
        if self.usage["monthly_count"] >= 1500:
            return False, "Monthly API limit reached (1500 posts)."

        try:
            media = self.api_v1.media_upload(image_path)
            media_id = media.media_id

            response = self.client.create_tweet(text=text, media_ids=[media_id])

            self.usage["monthly_count"] += 1
            self._save_usage()
            return True, f"Successfully posted image: {response.data['id']}"
        except Exception as e:
            return False, f"Failed to post image: {str(e)}"

poster = Poster()
