from prometheus_client import Counter, Gauge, Histogram

videos_processed_total = Counter(
    "pkg_videos_processed_total",
    "Total number of videos processed",
)

processing_duration_seconds = Histogram(
    "pkg_processing_duration_seconds",
    "Time spent processing a single video",
    buckets=(0.5, 1, 2, 5, 10, 30, 60, 120, 300),
)

embedding_generation_seconds = Histogram(
    "pkg_embedding_generation_seconds",
    "Time to generate embeddings",
    buckets=(0.1, 0.5, 1, 2, 5, 10),
)

active_users = Gauge(
    "pkg_active_users",
    "Number of active users in the last 24 hours",
)

community_refresh_seconds = Histogram(
    "pkg_community_refresh_seconds",
    "Duration of community detection jobs",
    buckets=(5, 10, 30, 60, 120, 300, 600),
)

