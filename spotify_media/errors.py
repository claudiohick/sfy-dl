"""Custom exceptions for spotify_media."""


class SpotifyMediaError(Exception):
    """Base exception for all spotify_media errors."""
    pass


class SpotifyAuthError(SpotifyMediaError):
    """Raised when authentication fails (Web API or librespot session)."""
    pass


class SpotifySearchError(SpotifyMediaError):
    """Raised when search operation fails."""
    pass


class SpotifyTrackNotFoundError(SpotifyMediaError):
    """Raised when a requested track ID/URI cannot be found or resolved."""
    pass


class SpotifyPlaybackError(SpotifyMediaError):
    """Raised when playback session, stream loading, or audio key resolution fails."""
    pass


class SpotifyDownloadError(SpotifyMediaError):
    """Raised when downloading/saving the audio stream fails."""
    pass
