"""Serves the built single-page frontend."""

from pathlib import PurePosixPath

from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException

FALLBACK_PAGE = "200.html"
# Unknown paths under these prefixes are real 404s, not pages.
NON_PAGE_PREFIXES = {"api", "mcp", "avatars", "img", "_app"}


class SpaStaticFiles(StaticFiles):
    async def check_config(self):
        """The build may be missing while developing. Then every path is a 404."""

    async def get_response(self, path, scope):
        try:
            return await super().get_response(path, scope)
        except HTTPException as error:
            first_segment = next(iter(PurePosixPath(path).parts), "")
            if error.status_code != 404 or first_segment in NON_PAGE_PREFIXES:
                raise
            return await super().get_response(FALLBACK_PAGE, scope)
