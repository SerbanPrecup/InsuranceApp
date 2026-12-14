from flask import g

PAGINATION_HEADERS = ["X-Total-Count", "X-Page", "X-Page-Size"]


def set_pagination_headers(*, total: int, page: int, page_size: int) -> None:
    """Remember the pagination headers for the current response."""
    g._pagination_headers = {
        "X-Total-Count": str(total),
        "X-Page": str(page),
        "X-Page-Size": str(page_size),
    }


def register_pagination_headers(app) -> None:
    @app.after_request
    def add_pagination_headers(response):
        headers = getattr(g, "_pagination_headers", None)
        if headers:
            response.headers.update(headers)
        return response
