"""Headless API views exposing Wagtail pages to Next.js storefront."""

import logging

from rest_framework import permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from apps.content.models import (
    CraftPage,
    HomePage,
    JournalPostPage,
    PolicyPage,
    StoryPage,
)

logger = logging.getLogger(__name__)


@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def home_content_view(request):
    """GET /api/v1/content/home"""
    home = HomePage.objects.live().first()
    if not home:
        return Response(
            {
                "hero": {
                    "headline": "Rediscover Yourself.",
                    "tagline": "Handcrafted South Indian Silk Sarees",
                    "cta_text": "Explore Sarees",
                    "cta_link": "/collections/kanjivaram-heritage",
                    "media_type": "image",
                    "media_url": None,
                    "image": None,
                    "video_url": None,
                },
                "story_snippet": "Same roots. New dreams. Tradition is the foundation, not the limit.",
            }
        )

    video_url = None
    if home.hero_video:
        try:
            video_url = home.hero_video.url
        except ValueError:
            video_url = None
    if not video_url and home.hero_video_url:
        video_url = home.hero_video_url

    image_url = home.hero_image.file.url if home.hero_image else None

    # Determine active media type: admin choice with smart fallback
    media_type = getattr(home, "hero_media_type", "image")
    if media_type == "video" and not video_url and image_url:
        media_type = "image"
    elif media_type == "image" and not image_url and video_url:
        media_type = "video"

    active_media_url = video_url if media_type == "video" else image_url

    # Strictly mutually exclusive for storefront: either video or image is returned
    return Response(
        {
            "hero": {
                "headline": home.hero_headline,
                "tagline": home.hero_tagline,
                "cta_text": home.hero_cta_text,
                "cta_link": home.hero_cta_link,
                "media_type": media_type,
                "media_url": active_media_url,
                "image": image_url if media_type == "image" else None,
                "video_url": video_url if media_type == "video" else None,
                "poster": image_url if media_type == "video" else None,
            },
            "story_snippet": home.brand_story_snippet,
        }
    )


@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def page_detail_view(request, slug):
    """GET /api/v1/content/pages/{slug}"""
    # Check Story, Craft, Policy
    story = StoryPage.objects.live().filter(slug=slug).first()
    if story:
        return Response(
            {
                "title": story.title,
                "subtitle": story.subtitle,
                "body": str(story.body),
                "hero_image": story.hero_image.file.url if story.hero_image else None,
            }
        )

    craft = CraftPage.objects.live().filter(slug=slug).first()
    if craft:
        return Response(
            {
                "title": craft.title,
                "subtitle": craft.subtitle,
                "body": str(craft.body),
            }
        )

    policy = PolicyPage.objects.live().filter(slug=slug).first()
    if policy:
        return Response(
            {
                "title": policy.title,
                "body": str(policy.body),
            }
        )

    return Response(
        {"code": "not_found", "message": "Content page not found.", "details": None},
        status=status.HTTP_404_NOT_FOUND,
    )


@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def journal_list_view(request):
    """GET /api/v1/content/journal"""
    posts = JournalPostPage.objects.live().order_by("-first_published_at")
    data = [
        {
            "slug": p.slug,
            "title": p.title,
            "author": p.author_name,
            "published_date": str(p.published_date),
            "reading_time_minutes": p.reading_time_minutes,
            "excerpt": p.excerpt,
            "cover_image": p.cover_image.file.url if p.cover_image else None,
        }
        for p in posts
    ]
    return Response(data)


@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def journal_detail_view(request, slug):
    """GET /api/v1/content/journal/{slug}"""
    post = JournalPostPage.objects.live().filter(slug=slug).first()
    if not post:
        return Response(
            {"code": "not_found", "message": "Journal post not found.", "details": None},
            status=status.HTTP_404_NOT_FOUND,
        )

    return Response(
        {
            "slug": post.slug,
            "title": post.title,
            "author": post.author_name,
            "published_date": str(post.published_date),
            "reading_time_minutes": post.reading_time_minutes,
            "excerpt": post.excerpt,
            "body": str(post.body),
            "cover_image": post.cover_image.file.url if post.cover_image else None,
        }
    )
