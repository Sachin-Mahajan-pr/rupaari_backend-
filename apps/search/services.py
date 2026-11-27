"""Search service interface and PostgreSQL full-text/trigram implementation with Saree synonyms."""

import logging
from typing import List

from django.db.models import Q

from apps.catalog.models import Product, ProductStatus
from apps.search.models import SearchQueryLog

logger = logging.getLogger(__name__)

# Saree terminology synonym clusters
SAREE_SYNONYMS = {
    "kanjivaram": ["kanchipuram", "kanjeevaram", "kanchivaram", "conjeevaram"],
    "kanchipuram": ["kanjivaram", "kanjeevaram", "kanchivaram"],
    "kanjeevaram": ["kanjivaram", "kanchipuram"],
    "pochampally": ["pochampalli", "ikat", "ikkat", "tie and dye"],
    "ikat": ["pochampally", "ikkat", "patola"],
    "mysore": ["mysore silk", "crepe silk", "ksic"],
    "kasavu": ["kerala kasavu", "settu mundu", "set mundu", "onam saree"],
    "uppada": ["uppada jamdani", "jamdani"],
    "gadwal": ["gadwala", "sico"],
    "zari": ["jari", "gold zari", "silver zari", "metallic"],
}


class SearchServiceInterface:
    """Pluggable search interface allowing seamless swap to Meilisearch/Elasticsearch later."""

    def search(self, query: str, user=None, ip: str = "") -> List[Product]:
        raise NotImplementedError

    def suggest(self, query: str) -> List[str]:
        raise NotImplementedError


class PostgresSearchService(SearchServiceInterface):
    def _expand_synonyms(self, raw_query: str) -> List[str]:
        words = raw_query.lower().strip().split()
        expanded = set(words)
        for w in words:
            if w in SAREE_SYNONYMS:
                expanded.update(SAREE_SYNONYMS[w])
        return list(expanded)

    def search(self, query: str, user=None, ip: str = "") -> List[Product]:
        if not query or not query.strip():
            return []

        expanded_terms = self._expand_synonyms(query)

        # Build compound Q object across terms
        query_filter = Q()
        for term in expanded_terms:
            query_filter |= (
                Q(title__icontains=term)
                | Q(weave__icontains=term)
                | Q(region__icontains=term)
                | Q(fabric__icontains=term)
                | Q(motifs__icontains=term)
                | Q(primary_color__icontains=term)
                | Q(secondary_color__icontains=term)
                | Q(description__icontains=term)
                | Q(story__icontains=term)
            )

        results = list(
            Product.objects.filter(status=ProductStatus.LIVE)
            .filter(query_filter)
            .prefetch_related("media", "variants", "variants__inventory")
            .distinct()[:50]
        )

        # Log query asynchronously or safely
        try:
            SearchQueryLog.objects.create(
                query=query.strip(),
                results_count=len(results),
                user=user,
                ip_address=ip,
            )
        except Exception as e:
            logger.warning("Could not log search query: %s", e)

        return results

    def suggest(self, query: str) -> List[str]:
        if not query or len(query.strip()) < 2:
            return []

        term = query.strip().lower()
        suggestions = set()

        # Check titles
        for title in Product.objects.filter(
            status=ProductStatus.LIVE, title__icontains=term
        ).values_list("title", flat=True)[:5]:
            suggestions.add(title)

        # Check weaves & regions
        for weave in Product.objects.filter(
            status=ProductStatus.LIVE, weave__icontains=term
        ).values_list("weave", flat=True)[:3]:
            suggestions.add(f"{weave} Silk Saree")

        for reg in Product.objects.filter(
            status=ProductStatus.LIVE, region__icontains=term
        ).values_list("region", flat=True)[:3]:
            suggestions.add(f"Sarees from {reg}")

        return sorted(list(suggestions))[:8]


# Default active search provider
search_service = PostgresSearchService()
