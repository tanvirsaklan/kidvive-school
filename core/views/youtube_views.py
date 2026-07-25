import logging
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from core.models import RecordedVideo

logger = logging.getLogger(__name__)


@login_required
def recorded_video_watch_start(request, video_id):
    video = get_object_or_404(RecordedVideo, id=video_id)
    yt_id = video.get_youtube_video_id()
    
    if not yt_id:
        return JsonResponse({'success': False, 'error': 'Invalid YouTube URL'}, status=400)
    
    # Return embed URL with parameters to disable controls/right-clicks and autostart
    embed_url = f"https://www.youtube.com/embed/{yt_id}?autoplay=1&modestbranding=1&rel=0&disablekb=1&enablejsapi=1"
    return JsonResponse({
        'success': True,
        'embed_url': embed_url,
        'youtube_id': yt_id
    })


@login_required
def recorded_video_watch_heartbeat(request, video_id):
    return JsonResponse({'success': True})


@login_required
def recorded_video_watch_close(request, video_id):
    return JsonResponse({'success': True})
