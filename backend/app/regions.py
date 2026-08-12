"""Geographic regions for survey filtering.

Definitions are approximate (simplified polygons) and intended for
survey-monitoring filters, not legal boundaries.
"""

# Simplified Egypt polygon as (lon, lat) vertices, clockwise.
# Traces: Mediterranean coast (Sallum -> Rafah), Gulf of Aqaba coast,
# Red Sea coast down to Ras Hadarba, Sudan border at 22N, western
# border back up to the coast.
EGYPT_POLYGON = [
    (25.0, 31.6),   # Sallum / Libyan border, Mediterranean coast
    (29.9, 31.2),   # Alexandria
    (31.4, 31.5),   # Rosetta / delta coast
    (32.3, 31.25),  # Port Said
    (33.8, 31.15),  # Arish
    (34.25, 31.1),  # Rafah (Egypt-Gaza border)
    (34.9, 29.5),   # Taba
    (34.4, 28.2),   # Sharm el-Sheikh
    (34.3, 27.7),   # Ras Mohammed
    (34.9, 25.1),   # Marsa Alam
    (36.3, 22.5),   # Ras Hadarba / Halaib
    (35.0, 22.0),   # Sudan border (22N parallel)
    (25.0, 22.0),   # SW corner (Libya/Sudan junction)
]

# Cheap bounding-box pre-filters per region: (min_lat, max_lat, min_lon, max_lon)
REGION_BBOX = {
    "egypt": (22.0, 31.6, 25.0, 36.3),
}


def bbox_for(region: str) -> tuple | None:
    """Return (min_lat, max_lat, min_lon, max_lon) for a named region, or None."""
    return REGION_BBOX.get(region.lower())


def _point_in_polygon(lat: float, lon: float, polygon: list) -> bool:
    """Ray-casting point-in-polygon test (lon, lat vertices)."""
    inside = False
    n = len(polygon)
    x, y = lon, lat
    j = n - 1
    for i in range(n):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
            inside = not inside
        j = i
    return inside


def region_contains(lat: float, lon: float, region: str = "egypt") -> bool:
    """Check whether a coordinate falls inside a named region (bbox + polygon)."""
    bbox = bbox_for(region)
    if bbox is None:
        return True  # unknown region: no restriction
    min_lat, max_lat, min_lon, max_lon = bbox
    if not (min_lat <= lat <= max_lat and min_lon <= lon <= max_lon):
        return False
    if region.lower() == "egypt":
        return _point_in_polygon(lat, lon, EGYPT_POLYGON)
    return True
