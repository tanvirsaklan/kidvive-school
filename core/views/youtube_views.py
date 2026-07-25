import os
import logging
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.http import JsonResponse
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from core.models import RecordedVideo, YouTubeCredentials
from core.youtube_helper import set_video_privacy

# Allow HTTP for local oauth callback testing
os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'

# Google OAuth flow imports
from google_auth_oauthlib.flow import Flow

logger = logging.getLogger(__name__)

def cleanup_expired_youtube_videos():
    """
    Finds all YouTube videos that are currently marked as unlisted, 
    but have not received a heartbeat for more than 2 minutes. 
    Resets them to private on YouTube.
    """
    # 2 minutes without heartbeat is considered expired
    expiry_time = timezone.now() - timezone.timedelta(minutes=2)
    expired_videos = RecordedVideo.objects.filter(is_unlisted=True, unlisted_at__lt=expiry_time)
    
    for video in expired_videos:
        video_id = video.get_youtube_video_id()
        if video_id:
            logger.info("Auto-cleanup: Resetting expired video %s to private", video_id)
            success = set_video_privacy(video_id, 'private')
            if success:
                video.is_unlisted = False
                video.active_viewers = 0
                video.save()


@login_required
def recorded_video_watch_start(request, video_id):
    # Perform cleanup of expired sessions first
    cleanup_expired_youtube_videos()
    
    video = get_object_or_404(RecordedVideo, id=video_id)
    yt_id = video.get_youtube_video_id()
    
    if not yt_id:
        return JsonResponse({'success': False, 'error': 'Invalid YouTube URL'}, status=400)
    
    # If the video is not currently unlisted, toggle it to unlisted
    if not video.is_unlisted:
        success = set_video_privacy(yt_id, 'unlisted')
        if not success:
            return JsonResponse({'success': False, 'error': 'Failed to toggle YouTube video privacy. Check credentials.'}, status=500)
        video.is_unlisted = True
    
    video.active_viewers += 1
    video.unlisted_at = timezone.now()
    video.save()
    
    # Return embed URL with parameters to disable controls/right-clicks and autostart
    embed_url = f"https://www.youtube.com/embed/{yt_id}?autoplay=1&modestbranding=1&rel=0&disablekb=1&enablejsapi=1"
    return JsonResponse({
        'success': True,
        'embed_url': embed_url
    })


@login_required
def recorded_video_watch_heartbeat(request, video_id):
    video = get_object_or_404(RecordedVideo, id=video_id)
    if video.is_unlisted:
        video.unlisted_at = timezone.now()
        video.save()
    return JsonResponse({'success': True})


@login_required
def recorded_video_watch_close(request, video_id):
    video = get_object_or_404(RecordedVideo, id=video_id)
    if video.active_viewers > 0:
        video.active_viewers -= 1
        
    if video.active_viewers <= 0 and video.is_unlisted:
        yt_id = video.get_youtube_video_id()
        if yt_id:
            set_video_privacy(yt_id, 'private')
        video.is_unlisted = False
        video.active_viewers = 0
        
    video.save()
    return JsonResponse({'success': True})


@login_required
def admin_youtube_connect(request):
    # Only allow Admin role
    if request.user.role != 'ADMIN':
        return redirect('home')
        
    if request.method == 'POST':
        client_id = request.POST.get('client_id', '').strip()
        client_secret = request.POST.get('client_secret', '').strip()
        
        if not client_id or not client_secret:
            return render(request, 'admin/youtube_connect.html', {'error': 'Both Client ID and Client Secret are required.'})
            
        try:
            flow = Flow.from_client_config(
                {
                    "web": {
                        "client_id": client_id,
                        "client_secret": client_secret,
                        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                        "token_uri": "https://oauth2.googleapis.com/token",
                    }
                },
                scopes=["https://www.googleapis.com/auth/youtube.force-ssl"],
                redirect_uri=request.build_absolute_uri(reverse('admin_youtube_oauth_callback'))
            )
            authorization_url, state = flow.authorization_url(access_type="offline", prompt="consent")
            
            # Store parameters in session temporarily
            request.session['yt_client_id'] = client_id
            request.session['yt_client_secret'] = client_secret
            request.session['yt_oauth_state'] = state
            
            return redirect(authorization_url)
        except Exception as e:
            logger.exception("Error initializing YouTube OAuth Flow: %s", e)
            return render(request, 'admin/youtube_connect.html', {'error': f"Failed to start OAuth flow: {str(e)}"})
            
    # GET request: show connection page
    credentials = YouTubeCredentials.objects.first()
    return render(request, 'admin/youtube_connect.html', {'credentials': credentials})


@login_required
def admin_youtube_oauth_callback(request):
    if request.user.role != 'ADMIN':
        return redirect('home')
        
    client_id = request.session.get('yt_client_id')
    client_secret = request.session.get('yt_client_secret')
    state = request.session.get('yt_oauth_state')
    
    if not client_id or not client_secret:
        return render(request, 'admin/youtube_connect.html', {'error': 'Session credentials missing. Please try again.'})
        
    try:
        flow = Flow.from_client_config(
            {
                "web": {
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                }
            },
            scopes=["https://www.googleapis.com/auth/youtube.force-ssl"],
            state=state,
            redirect_uri=request.build_absolute_uri(reverse('admin_youtube_oauth_callback'))
        )
        
        # Complete authentication
        flow.fetch_token(authorization_response=request.build_absolute_uri())
        credentials = flow.credentials
        
        # Save credentials (overwrite existing ones)
        YouTubeCredentials.objects.all().delete()
        YouTubeCredentials.objects.create(
            client_id=client_id,
            client_secret=client_secret,
            refresh_token=credentials.refresh_token
        )
        
        # Clean up session keys
        request.session.pop('yt_client_id', None)
        request.session.pop('yt_client_secret', None)
        request.session.pop('yt_oauth_state', None)
        
        return render(request, 'admin/youtube_connect.html', {
            'success': 'Successfully linked YouTube channel! Private videos will now toggle status automatically when played.',
            'credentials': YouTubeCredentials.objects.first()
        })
    except Exception as e:
        logger.exception("OAuth Callback Error: %s", e)
        return render(request, 'admin/youtube_connect.html', {
            'error': f"Failed to complete authentication: {str(e)}"
        })
