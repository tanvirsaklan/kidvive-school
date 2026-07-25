import logging
from django.conf import settings
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from google.auth.transport.requests import Request
from core.models import YouTubeCredentials

logger = logging.getLogger(__name__)

def get_youtube_credentials():
    """
    Retrieves OAuth credentials from database or settings.
    """
    db_creds = YouTubeCredentials.objects.first()
    
    # Check settings first, fall back to db
    client_id = getattr(settings, 'YOUTUBE_CLIENT_ID', None)
    client_secret = getattr(settings, 'YOUTUBE_CLIENT_SECRET', None)
    
    if db_creds:
        if not client_id and db_creds.client_id:
            client_id = db_creds.client_id
        if not client_secret and db_creds.client_secret:
            client_secret = db_creds.client_secret
        refresh_token = db_creds.refresh_token
    else:
        refresh_token = getattr(settings, 'YOUTUBE_REFRESH_TOKEN', None)

    if not client_id or not client_secret or not refresh_token:
        logger.error("Missing YouTube OAuth Client ID, Secret, or Refresh Token config.")
        return None

    creds = Credentials(
        token=None,  # Will be refreshed automatically
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret
    )
    
    try:
        # Refresh the credentials
        creds.refresh(Request())
        return creds
    except Exception as e:
        logger.exception("Failed to refresh YouTube access token: %s", e)
        return None

def set_video_privacy(video_id, privacy_status):
    """
    Sets a YouTube video privacy status to 'private' or 'unlisted'.
    """
    if privacy_status not in ['private', 'unlisted']:
        logger.error("Invalid privacy status: %s", privacy_status)
        return False

    creds = get_youtube_credentials()
    if not creds:
        logger.error("Could not obtain YouTube API credentials.")
        return False

    try:
        youtube = build('youtube', 'v3', credentials=creds)
        request = youtube.videos().update(
            part="status",
            body={
                "id": video_id,
                "status": {
                    "privacyStatus": privacy_status
                }
            }
        )
        response = request.execute()
        logger.info("Successfully set YouTube video %s to %s", video_id, privacy_status)
        return True
    except Exception as e:
        logger.exception("Error updating YouTube video %s privacy: %s", video_id, e)
        return False
